"""Each version's plain-English summary (diff/summary.py), worked out once.

Versions never change, so a summary is kept in ``.r3v/summaries.json``
(keyed by version id) the first time it's asked for, and history lists it
from then on. The file is only a cache: when it's missing or broken it's
made again, and R3V leaves it alone.
"""

from __future__ import annotations

import json
import os
from typing import TYPE_CHECKING

from ..diff.diff import SetDiff
from ..diff.summary import summarize
from ..store.manifest import Manifest
from ..store.store import write_atomic
from .repo import is_set

if TYPE_CHECKING:
    from . import Repo

SUMMARIES_FILE = "summaries.json"


class SummariesMixin:
    """The Repo's version summaries."""

    def _summaries_path(self: Repo) -> str:
        return os.path.join(self.dir, SUMMARIES_FILE)

    def summaries(self: Repo) -> dict[str, str]:
        """The summaries worked out so far, by version id ({} when none, or the cache can't be read)."""
        try:
            with open(self._summaries_path(), encoding="utf-8") as f:
                data = json.load(f)
        except (OSError, ValueError):
            return {}
        return {k: v for k, v in data.items() if isinstance(v, str)} if isinstance(data, dict) else {}

    def summary(self: Repo, id: str) -> str:
        """A version's summary: from the cache, or worked out and kept.

        Returns:
            One line, or "" when there's nothing worth naming (or for the first version).
        """
        cached = self.summaries()
        if id in cached:
            return cached[id]
        m = self.load(id)
        text = self._summarize(self.load(m.parents[0]), m) if m.parents else ""
        cached[id] = text
        try:  # (a cache: a read-only folder or a full disk only means working it out again next time)
            write_atomic(self._summaries_path(), (json.dumps(cached, indent=0, ensure_ascii=False) + "\n").encode())
        except OSError:
            pass
        return text

    def _summarize(self: Repo, a: Manifest, b: Manifest) -> str:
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
                d = self.stored_set_diff(af[c.from_ or c.path].hash, b.file_map()[c.path].hash)
                if d is not None:
                    sets.append(d)
            else:
                other += 1
        return summarize(sets, added, deleted, other)
