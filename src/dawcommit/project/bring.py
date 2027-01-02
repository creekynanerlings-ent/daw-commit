"""Bringing one track back from an old version into the set as it is now.

The track-level merge (merge/merge.py) does the work, so the result is
repaired the way a merge is (sends, clip slots, pointee ids, references).
The old version is "theirs" and today's set is "ours"; the base is the old
set with the tracks being brought swapped for today's (or left out when
today's set no longer has them). To the merge, then, theirs changed only
those tracks, so only they come in, and everything else stays as it is now.

A group track brings the tracks in it. Samples the brought tracks play that
are missing from the folder are put back from the version too. What the set
(and those samples) are now is kept first, as for a restore, so
``dcm discard --undo`` puts it all back.

DAW Commit's own: R3V has no such command.
"""

from __future__ import annotations

import json
import os

from ..als.als import LiveSet, Track
from ..merge.merge import merge
from ..store.store import hash_file, write_atomic
from .repo import R3VError, short

MAX_NAME = 120


class CantBring(R3VError):
    """What was asked for isn't there (the version's set, the track, the set now): a 400, not a failure."""

    code = "usage"


def _stored_set(r, version: str, path: str) -> LiveSet:
    f = r.load(version).file_map().get(path)
    if f is None:
        raise CantBring(f"{path} isn't in version {short(version)}")
    try:
        return LiveSet.from_gzip(r.read_object(f.hash))
    except Exception as e:
        raise R3VError(f"{path} in version {short(version)} can't be read as a Live Set: {e}") from e


def tracks(r, ref: str, path: str) -> dict:
    """The tracks of a set in a version, in Live's order.

    Args:
        r: The repo.
        ref: The version.
        path: The set, project-relative.

    Returns:
        ``{"version", "set", "tracks": [{"id", "name", "kind", "group"}]}``;
        ``group`` is the id of the group track it's in ("" when none), and
        ``here`` says whether today's set has a track with that id.
    """
    id, _ = r.resolve_version_or_branch(ref)
    old = _stored_set(r, id, path)
    try:
        now = set(LiveSet.load(r.abs(path)).track_by_id()) if os.path.isfile(r.abs(path)) else set()
    except Exception:
        now = set()
    return {"version": id, "set": path, "tracks": [
        {"id": t.id, "name": t.name, "kind": t.kind, "group": "" if t.group_id == "-1" else t.group_id,
         "here": t.id in now} for t in old.tracks()]}


def _pick(s: LiveSet, track: str) -> Track:
    by_id = s.track_by_id()
    if track in by_id:
        return by_id[track]
    named = [t for t in s.tracks() if t.name.casefold() == track.casefold()]
    if len(named) == 1:
        return named[0]
    if named:
        raise CantBring(f"more than one track is called {track!r}: give its id ({', '.join(t.id for t in named)})")
    raise CantBring(f"no track {track!r} in that version's set")


def _with_members(s: LiveSet, top: str) -> list[str]:
    """The track and, for a group, every track inside it (groups in groups too)."""
    out = [top]
    for t in s.tracks():  # (Live lists a group before the tracks in it)
        if t.group_id in out and t.id not in out:
            out.append(t.id)
    return out


def _project_samples(r, tracks_: list[Track]) -> list[str]:
    """The project-relative paths of the samples these tracks play."""
    root = r.root.replace("\\", "/").rstrip("/") + "/"
    out: list[str] = []
    for t in tracks_:
        for sr in t.elem.iter("SampleRef"):
            fr = sr.child("FileRef")
            if fr is None:
                continue
            rel = fr.val("RelativePath", "").replace("\\", "/") if fr.val("RelativePathType", "") == "3" else ""
            path = fr.val("Path", "").replace("\\", "/")
            if not rel and path.startswith(root):
                rel = path[len(root):]
            if rel and rel not in out:
                out.append(rel)
    return out


def _rename(e, suffix: str) -> None:
    user, eff = e.need("Name/UserName"), e.need("Name/EffectiveName")
    name = (user.attr("Value") or eff.attr("Value"))[:MAX_NAME]
    user.set("Value", name + suffix)
    eff.set("Value", name + suffix)


def bring(r, ref: str, path: str, track: str, keep_both: bool = False) -> dict:
    """Puts one track (with a group's tracks) back into a set as it was in a version.

    Args:
        r: The repo, locked.
        ref: The version to take the track from.
        path: The set, project-relative: it must be in the folder now.
        track: The track's id, or its name when only one track has it.
        keep_both: Add it as a copy, "<name> (from <version>)", and leave
            today's track as it is.

    Returns:
        ``{"version", "set", "tracks": [names brought], "copy": bool,
        "samples": [paths put back], "can_undo": True}``.

    Raises:
        R3VError: The version, set or track isn't there, or the result
            wouldn't be a set Live can open.
    """
    r.guard_switch()
    id, _ = r.resolve_version_or_branch(ref)
    old = _stored_set(r, id, path)
    if not os.path.isfile(r.abs(path)):
        raise CantBring(f"{path} isn't in the folder now: restore the whole set instead")
    try:
        now = LiveSet.load(r.abs(path))
    except Exception as e:
        raise R3VError(f"{path} can't be read as a Live Set now: {e}") from e
    top = _pick(old, track)
    ids = _with_members(old, top.id)
    now_by_id = now.track_by_id()
    copy = keep_both and top.id in now_by_id

    base = old.clone()
    base_by_id = base.track_by_id()
    tracks_elem = base.tracks_elem()
    for tid in ids:
        b = base_by_id[tid].elem
        if tid in now_by_id and not copy:
            tracks_elem.replace(b, now_by_id[tid].elem.clone())
        else:
            tracks_elem.remove(b)
    res = merge(base, now, old, "ours")
    if res.conflicts or res.issues:
        why = "; ".join([c.description for c in res.conflicts] + res.issues)
        raise R3VError(f"the track couldn't be brought back cleanly ({why}): nothing was changed")
    merged = res.merged
    brought = [t for t in merged.tracks() if ((t.id not in now_by_id) if copy else (t.id in ids))]
    if copy:
        msg = r.load(id).message
        title = msg.splitlines()[0][:40] if msg else short(id)
        for t in brought:
            _rename(t.elem, f" (from {title})")

    missing = [p for p in _project_samples(r, [t for t in old.tracks() if t.id in ids])
               if not os.path.exists(r.abs(p)) and p in r.load(id).file_map()]
    r._keep_paths([path, *missing])
    merged.save(r.abs(path, write=True))
    for p in missing:
        r.restore_file(p, id)
    rec = r.discarded()
    if rec is not None:  # (what undo checks: these files are still as this left them)
        rec["restored"] = {p: hash_file(r.abs(p))[0] for p in [path, *missing]}
        rec["version"] = id
        write_atomic(r._discarded_path(), (json.dumps(rec, indent=2) + "\n").encode())
    return {"version": id, "set": path, "tracks": [t.name for t in brought],
            "copy": copy, "samples": missing, "can_undo": True}
