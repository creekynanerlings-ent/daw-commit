"""Who changed each track, and when: for each track of a set in a version,
the version that last changed it (on the way to that version, following
first parents, as History's "This branch" does).

A track counts as changed when what it is (merge's track_fingerprint:
everything but its sends, placement and empty clip slots) differs from the
version before. A track merged in from a branch shows the merge.

What each stored set's tracks are is kept in ``.r3v/blame.json``, by the
set's content hash, so asking again reads no set twice. It's a cache: when
it's missing or broken it's made again, and R3V leaves it alone.

DAW Commit's own: R3V has no such command.
"""

from __future__ import annotations

import hashlib
import json
import os
import threading

from ..als.als import LiveSet
from ..merge.merge import track_fingerprint
from ..store.store import write_atomic
from .bring import CantBring

FILE = "blame.json"
FORMAT = 1
KEEP = 2000  # (sets kept in the cache; the oldest go first)
_lock = threading.Lock()


def _fps(r, h: str, cache: dict) -> dict[str, str]:
    """{track id: short fingerprint} for the stored set with content hash h."""
    got = cache.get(h)
    if got is not None:
        return got
    try:
        s = LiveSet.from_gzip(r.read_object(h))
        got = {t.id: hashlib.sha256(track_fingerprint(t).encode()).hexdigest()[:16] for t in s.tracks()}
    except Exception:  # (a set this can't read: its tracks count as changed)
        got = {}
    cache[h] = got
    return got


def _load(r) -> dict:
    try:
        with open(os.path.join(r.dir, FILE), encoding="utf-8") as f:
            data = json.load(f)
        if isinstance(data, dict) and data.get("format") == FORMAT and isinstance(data.get("sets"), dict):
            return data["sets"]
    except (OSError, ValueError):
        pass
    return {}


def _save(r, sets: dict) -> None:
    with _lock:
        keep = dict(list(sets.items())[-KEEP:])
        try:  # (a cache: a read-only folder or a full disk only means reading the sets again next time)
            write_atomic(os.path.join(r.dir, FILE), json.dumps({"format": FORMAT, "sets": keep}).encode())
        except OSError:
            pass


def blame(r, ref: str, path: str) -> dict:
    """The version that last changed each track of a set, on the way to a version.

    Args:
        r: The repo.
        ref: The version (or branch).
        path: The set, project-relative.

    Returns:
        ``{"version", "set", "tracks": [{"id", "name", "changed": {"version",
        "time", "author", "title"}}]}``, in Live's order.

    Raises:
        CantBring: The set isn't in that version.
    """
    id, _ = r.resolve_version_or_branch(ref)
    chain = r.first_parent(id)
    sets = _load(r)
    before = len(sets)

    def set_hash(i: int) -> str:
        f = r.load(chain[i].id).file_map().get(path)
        return f.hash if f is not None else ""

    top = set_hash(0)
    if not top:
        raise CantBring(f"{path} isn't in that version")
    s = LiveSet.from_gzip(r.read_object(top))
    names = [(t.id, t.name) for t in s.tracks()]
    now = _fps(r, top, sets)
    when = {tid: 0 for tid, _ in names}  # (track id -> index in chain of the version that last changed it)
    open_ = set(when)
    h_prev = top
    for i in range(1, len(chain)):
        if not open_:
            break
        h = set_hash(i)
        if h == h_prev:  # (the set itself didn't change: nor did any track)
            for tid in open_:
                when[tid] = i
            continue
        old = _fps(r, h, sets) if h else {}
        for tid in list(open_):
            if old.get(tid) == now.get(tid) and tid in old:
                when[tid] = i
            else:
                open_.discard(tid)
        h_prev = h
    if len(sets) != before:
        _save(r, sets)

    def who(i: int) -> dict:
        m = chain[i]
        return {"version": m.id, "time": m.time, "author": m.author,
                "title": (m.message or "").splitlines()[0] if m.message else ""}

    return {"version": id, "set": path, "tracks": [{"id": tid, "name": n, "changed": who(when[tid])} for tid, n in names]}
