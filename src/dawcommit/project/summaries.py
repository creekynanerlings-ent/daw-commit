"""Each version's plain-English summary (diff/summary.py), worked out once,
and the names in each Live Set (tracks, devices, samples), for search.

Versions never change, so both are kept in ``.r3v/summaries.json`` the
first time they're worked out, and history lists them from then on::

    {"format": 2,
     "summaries": {"<version id>": "Bass down 14 dB"},
     "names": [["Bass", "Reverb", "Kick.wav"], ...],   # each set of names once
     "sets": {"<set hash>": 0}}                         # a set's names, by index

Most versions only change values, so their sets share one list of names.
A search never works anything out: it reads what's here (the engine fills
the rest in the background, summaries.Filler in server/). The file is only a
cache: when it's missing or broken it's made again, and R3V leaves it alone.
"""

from __future__ import annotations

import json
import ntpath
import os
import posixpath
import threading
import time
from collections import OrderedDict
from collections.abc import Callable, Iterable
from typing import TYPE_CHECKING

from ..als.als import UNREADABLE, LiveSet
from ..diff.diff import SetDiff
from ..diff.diff import diff as set_diff
from ..diff.explain import explain
from ..diff.summary import device_name, summarize
from ..store.manifest import Manifest
from ..store.store import write_atomic
from .repo import R3VError, is_set

if TYPE_CHECKING:
    from . import Repo

SUMMARIES_FILE = "summaries.json"
FORMAT = 3  # (raised whenever summarize() words things differently: old caches are worked out again)

BATCH_SECONDS = 2.0  # work out summaries for this long, then save them together
SETS_KEPT = 4  # parsed sets kept while summarizing (a version's set is the next one's older side)

# One writer at a time in this process (the engine's commands and its
# background filling): each adds to what's there, then saves.
_write_lock = threading.Lock()


class Cache:
    """What summaries.json holds, read once."""

    def __init__(self, data: dict | None = None) -> None:
        data = data or {}
        s = data.get("summaries")
        self.summaries: dict[str, str] = {k: v for k, v in s.items() if isinstance(v, str)} if isinstance(s, dict) else {}
        names = data.get("names")
        self.names: list[list[str]] = [n for n in names if isinstance(n, list)] if isinstance(names, list) else []
        sets = data.get("sets")
        self.sets: dict[str, int] = ({k: v for k, v in sets.items() if isinstance(v, int) and 0 <= v < len(self.names)}
                                     if isinstance(sets, dict) else {})
        self._joined: dict[int, str] = {}

    def names_of(self, m: Manifest) -> str | None:
        """The names in a version's sets, casefolded and joined (for search);
        None when a set's names aren't known yet."""
        parts = []
        for f in m.files or []:
            if is_set(f.path):
                i = self.sets.get(f.hash)
                if i is None:
                    return None
                if i not in self._joined:
                    self._joined[i] = "\n".join(self.names[i]).casefold()
                parts.append(self._joined[i])
        return "\n".join(parts)

    def add_names(self, set_hash: str, names: list[str]) -> None:
        """Keeps a set's names (sets with the same names share one list)."""
        try:
            i = self.names.index(names)
        except ValueError:
            self.names.append(names)
            i = len(self.names) - 1
        self.sets[set_hash] = i

    def merge(self, other: Cache) -> None:
        """Adds what other knows that this doesn't (another writer's work)."""
        self.summaries = {**other.summaries, **self.summaries}
        for h, i in other.sets.items():
            if h not in self.sets:
                self.add_names(h, other.names[i])

    def json(self) -> bytes:
        """The file's bytes."""
        return (json.dumps({"format": FORMAT, "summaries": self.summaries, "names": self.names, "sets": self.sets},
                           ensure_ascii=False, separators=(",", ":")) + "\n").encode()


def set_names(s: LiveSet) -> list[str]:
    """The names in a set a musician might search for: its tracks, their
    devices, and the samples it uses (file names), each once, in order."""
    out: dict[str, None] = {}
    for t in s.tracks():
        if t.name:
            out[t.name] = None
        for d in t.device_names():
            out[device_name(d)] = None
    for ref in s.sample_refs():
        p = ref.path or ref.relative_path
        if p:
            out[(ntpath if "\\" in p else posixpath).basename(p)] = None
    return list(out)


class SummariesMixin:
    """The Repo's version summaries."""

    def _summaries_path(self: Repo) -> str:
        return os.path.join(self.dir, SUMMARIES_FILE)

    def summary_cache(self: Repo) -> Cache:
        """What's kept so far (empty when nothing is, or the file can't be read)."""
        try:
            with open(self._summaries_path(), encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return Cache()
        if not isinstance(data, dict) or data.get("format") != FORMAT:
            return Cache()  # (an older cache: made again)
        return Cache(data)

    def summaries(self: Repo) -> dict[str, str]:
        """The summaries worked out so far, by version id."""
        return self.summary_cache().summaries

    def _save_cache(self: Repo, c: Cache) -> None:
        with _write_lock:
            c.merge(self.summary_cache())
            try:  # (a cache: a read-only folder or a full disk only means working it out again next time)
                write_atomic(self._summaries_path(), c.json())
            except OSError:
                pass

    def summary(self: Repo, id: str) -> str:
        """A version's summary: from the cache, or worked out and kept.

        Returns:
            One line, or "" when there's nothing worth naming (or for the first version).
        """
        c = self.summary_cache()
        if id not in c.summaries:
            self.summarize_versions([id], cache=c)
        return c.summaries.get(id, "")

    def unsummarized(self: Repo, cache: Cache | None = None) -> list[str]:
        """Every version of every branch with no summary yet, newest first."""
        c = cache or self.summary_cache()
        heads = [h for h in self.branch_heads().values() if h] + [self.head()]
        return [m.id for m in self.log_from(heads) if m.id not in c.summaries]

    def summarize_versions(self: Repo, ids: Iterable[str], cache: Cache | None = None, budget: float = 0,
                           stop: Callable[[], bool] = lambda: False,
                           progress: Callable[[int], None] = lambda n: None) -> int:
        """Works out the summaries (and the sets' names) of versions that have none yet.

        Each set is read once while it's needed (a version's set is the next
        older one's newer side), and what's worked out is saved together:
        after each budget's worth of seconds, and at the end.

        Args:
            ids: The versions, best newest first.
            cache: The cache to add to (read from disk when not given).
            budget: Save every this many seconds (0: only at the end).
            stop: Asked before each version: True stops (what's done is saved).
            progress: Told how many versions are done so far.

        Returns:
            How many versions were summarized.
        """
        c = cache or self.summary_cache()
        sets: OrderedDict[str, LiveSet | None] = OrderedDict()

        def load_set(h: str) -> LiveSet | None:
            if h in sets:
                sets.move_to_end(h)
                return sets[h]
            try:
                s: LiveSet | None = LiveSet.from_gzip(self.read_object(h))
            except (*UNREADABLE, R3VError):  # (a version from a team: its set isn't here)
                s = None
            sets[h] = s
            if len(sets) > SETS_KEPT:
                sets.popitem(last=False)
            return s

        done = 0
        last_save = time.monotonic()
        dirty = False
        for id in ids:
            if id in c.summaries:
                continue
            if stop():
                break
            m = self.load(id)
            c.summaries[id] = self._summarize(self.load(m.parents[0]), m, load_set) if m.parents else ""
            for f in m.files or []:  # (sets added in this version, or the first one's: their names)
                if is_set(f.path) and f.hash not in c.sets:
                    s = load_set(f.hash)
                    if s is not None:
                        c.add_names(f.hash, set_names(s))
            done += 1
            dirty = True
            progress(done)
            if budget and time.monotonic() - last_save >= budget:
                self._save_cache(c)
                last_save, dirty = time.monotonic(), False
        if dirty:
            self._save_cache(c)
        return done

    def _summarize(self: Repo, a: Manifest, b: Manifest, load_set: Callable[[str], LiveSet | None]) -> str:
        sets: list[SetDiff] = []
        added: list[str] = []
        deleted: list[str] = []
        other = 0
        af = a.file_map()
        for c in self.changes_between(a, b):
            if c.status == "added":
                added.append(c.path)
            elif c.status == "deleted":
                deleted.append(c.path)
            elif c.status == "renamed" and not c.edited:
                other += 1
            elif is_set(c.path) and (c.from_ or c.path) in af:
                old, new = load_set(af[c.from_ or c.path].hash), load_set(b.file_map()[c.path].hash)
                if old is not None and new is not None:
                    sets.append(explain(old, new, set_diff(old, new)))  # (said exactly: no sample bookkeeping)
            else:
                other += 1
        return summarize(sets, added, deleted, other)
