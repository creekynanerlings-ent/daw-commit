"""What changed in each file, in plain words, for the Changes tab and
History: never only "Changed".

- A Live Set: its changes said exactly (diff.explain) and a one-line
  summary; "Only Live's view changed" when nothing musical did.
- A sample: its length, sample rate and channels (read from the file's
  header: WAV, AIFF, FLAC), its size, and the tracks that play it.
- A moved file: from where to where, and whether the sets play it from
  the new place.
- A text file (lyrics, notes): the lines added and removed.
- Anything else: what kind of file it is, and its size before and after.

Only a file's first bytes are read (a sample's header), so a big song's
Changes stay quick.
"""

from __future__ import annotations

import os
import struct
from collections.abc import Callable
from typing import BinaryIO

from ..als.als import LiveSet
from ..diff.summary import summarize
from ..diff.textdiff import hunks as text_hunks
from ..diff.textdiff import split as text_split
from .repo import Change, is_set

AUDIO = (".wav", ".wave", ".aif", ".aiff", ".aifc", ".flac", ".mp3", ".ogg", ".m4a")
TEXT = (".txt", ".md", ".lrc", ".csv", ".rtf")
KINDS = {".amxd": "Max for Live device", ".adg": "Live rack preset", ".adv": "Live device preset",
         ".alc": "Live clip", ".agr": "Live groove", ".ams": "Live sample (Meld or Wavetable)",
         ".mid": "MIDI file", ".midi": "MIDI file", ".fxp": "plug-in preset", ".fxb": "plug-in preset bank",
         ".vstpreset": "plug-in preset", ".aupreset": "plug-in preset", ".nki": "Kontakt instrument",
         ".png": "picture", ".jpg": "picture", ".jpeg": "picture", ".pdf": "PDF",
         ".mp4": "video", ".mov": "video", ".txt": "text", ".md": "text"}
HEADER_BYTES = 1 << 20  # how much of a sample is read, at most, to find its length
MAX_TEXT_LINES = 8  # lines of a text file's change listed; the rest are counted
MAX_TEXT_BYTES = 1 << 20

Opener = Callable[[str], "BinaryIO | None"]


def size_text(n: int) -> str:
    """A size for people: "740 KB", "3.7 GB" (format.ts bytes, the same)."""
    units = ["bytes", "KB", "MB", "GB", "TB"]
    f, i = float(n), 0
    while f >= 1000 and i < len(units) - 1:
        f /= 1000
        i += 1
    if i == 0:
        return f"{n} bytes"
    return f"{f:.1f} {units[i]}" if f < 10 else f"{round(f)} {units[i]}"


# --- a sample's header ---


def _ext80(b: bytes) -> float:
    """An AIFF sample rate: an 80-bit IEEE extended float."""
    exp = ((b[0] & 0x7F) << 8) | b[1]
    mant = int.from_bytes(b[2:10], "big")
    if exp == 0 and mant == 0:
        return 0.0
    return mant * 2.0 ** (exp - 16383 - 63)


def audio_info(f: BinaryIO) -> dict | None:
    """A sample's length, rate and channels, from its header.

    Args:
        f: The file, at its start.

    Returns:
        ``{"seconds", "rate", "channels"}``, or None when this can't tell
        (another format, or a header it doesn't know).
    """
    read = 0

    def take(n: int) -> bytes:
        nonlocal read
        read += n
        return f.read(n) if read <= HEADER_BYTES else b""

    def skip(n: int) -> bool:
        nonlocal read
        try:
            f.seek(n, os.SEEK_CUR)
            return True
        except (OSError, ValueError):  # (a stream that can't seek: read past it)
            if read + n > HEADER_BYTES:
                return False
            take(n)
            return True

    head = take(12)
    if head[:4] in (b"RIFF", b"RIFX") and head[8:12] == b"WAVE":
        e = "<" if head[:4] == b"RIFF" else ">"
        rate = channels = align = 0
        while True:
            h = take(8)
            if len(h) < 8:
                return None
            cid, size = h[:4], struct.unpack(e + "I", h[4:])[0]
            if cid == b"fmt ":
                body = take(size)
                if len(body) < 16:
                    return None
                channels, rate = struct.unpack(e + "HI", body[2:8])
                align = struct.unpack(e + "H", body[12:14])[0]
            elif cid == b"data":
                if not (rate and align) or size == 0xFFFFFFFF:
                    return None
                return {"seconds": size / align / rate, "rate": rate, "channels": channels}
            elif not skip(size + (size & 1)):
                return None
    if head[:4] == b"FORM" and head[8:12] in (b"AIFF", b"AIFC"):
        while True:
            h = take(8)
            if len(h) < 8:
                return None
            cid, size = h[:4], struct.unpack(">I", h[4:])[0]
            if cid == b"COMM":
                body = take(size)
                if len(body) < 18:
                    return None
                channels, frames = struct.unpack(">HI", body[:6])
                hz = _ext80(body[8:18])
                return {"seconds": frames / hz if hz else 0.0, "rate": round(hz), "channels": channels}
            if not skip(size + (size & 1)):
                return None
    if head[:4] == b"fLaC":
        body = head[4:12] + take(34)  # (the first block is STREAMINFO: 4 bytes of header, then 34)
        if len(body) < 38 or body[0] & 0x7F != 0:
            return None
        si = body[4:38]
        bits = int.from_bytes(si[10:18], "big")
        rate = bits >> 44
        channels = ((bits >> 41) & 0x7) + 1
        total = bits & ((1 << 36) - 1)
        if not rate:
            return None
        return {"seconds": total / rate, "rate": rate, "channels": channels}
    return None


def _seconds(s: float) -> str:
    if s >= 60:
        m, sec = divmod(round(s), 60)
        return f"{m}:{sec:02d}"
    return f"{s:.2f} s" if s < 10 else f"{s:.1f} s"


def _channels(n: int) -> str:
    return {1: "mono", 2: "stereo"}.get(n, f"{n} channels")


def _rate(r: int) -> str:
    return f"{r / 1000:g} kHz"


# --- which tracks play a sample ---

_sets_cache: dict[tuple, dict[str, list[str]]] = {}


def _users_in(s: LiveSet, root: str) -> dict[str, list[str]]:
    """{sample path in the project, case folded: [track names]} for one set."""
    out: dict[str, list[str]] = {}
    root_n = root.replace("\\", "/").rstrip("/") + "/"
    for t in s.tracks():
        for sr in t.elem.iter("SampleRef"):
            fr = sr.child("FileRef")
            if fr is None:
                continue
            rel = fr.val("RelativePath", "").replace("\\", "/") if fr.val("RelativePathType", "") == "3" else ""
            path = fr.val("Path", "").replace("\\", "/")
            if not rel and path.startswith(root_n):
                rel = path[len(root_n):]
            if rel:
                names = out.setdefault(rel.casefold(), [])
                if t.name not in names:
                    names.append(t.name)
    return out


def sample_users(root: str, sets: list[tuple[str, Callable[[], LiveSet | None], tuple]]) -> dict[str, list[tuple[str, list[str]]]]:
    """Which tracks of which sets play each sample.

    Args:
        root: The project's folder.
        sets: (set path, a function reading it, a key that changes when it
            does) for each set.

    Returns:
        {sample path, case folded: [(set path, [track names])]}.
    """
    out: dict[str, list[tuple[str, list[str]]]] = {}
    for rel, load, key in sets:
        users = _sets_cache.get(key)
        if users is None:
            s = load()
            if s is None:
                continue
            users = _users_in(s, root)
            if len(_sets_cache) > 32:
                _sets_cache.clear()
            _sets_cache[key] = users
        for sample, tracks in users.items():
            out.setdefault(sample, []).append((rel, tracks))
    return out


def _named(names: list[str]) -> str:
    if len(names) <= 2:
        return " and ".join(names)
    return ", ".join(names[:2]) + f" and {len(names) - 2} more"


def _users_line(found: list[tuple[str, list[str]]], gone: bool = False) -> str:
    if not found:
        return "No Live Set uses it" if not gone else "No Live Set used it"
    where = "; ".join(f"{_named(tracks)} in {os.path.basename(s)}" for s, tracks in found)
    if gone:
        return f"Was used by {where}: Live will show it as missing"
    return f"Used by {where}"


# --- one file ---


def _folder(path: str) -> str:
    d = path.rsplit("/", 1)[0] if "/" in path else ""
    return (d or "the song's folder") + ("/" if d else "")


def _info(open_: Opener, path: str) -> dict | None:
    f = open_(path)
    if f is None:
        return None
    try:
        return audio_info(f)
    except (OSError, ValueError, struct.error):
        return None
    finally:
        f.close()


def _text(open_: Opener, path: str) -> list[str] | None:
    f = open_(path)
    if f is None:
        return []
    try:
        b = f.read(MAX_TEXT_BYTES + 1)
    except OSError:
        return None
    finally:
        f.close()
    if b"\0" in b or len(b) > MAX_TEXT_BYTES:
        return None
    try:
        return text_split(b.decode("utf-8"))
    except UnicodeDecodeError:
        return None


def _audio_line(new: dict | None, old: dict | None, size: int | None, old_size: int | None) -> str:
    bits = []
    if new:
        s = _seconds(new["seconds"])
        if old and abs(old["seconds"] - new["seconds"]) >= 0.005:
            s += f", was {_seconds(old['seconds'])}"
        bits.append(s)
        fmt = f"{_rate(new['rate'])} {_channels(new['channels'])}"
        if old and (old["rate"], old["channels"]) != (new["rate"], new["channels"]):
            fmt += f", was {_rate(old['rate'])} {_channels(old['channels'])}"
        bits.append(fmt)
    if size is not None:
        s = size_text(size)
        if old_size is not None and old_size != size:
            s += f", was {size_text(old_size)}"
        bits.append(s)
    return " · ".join(bits)


def file_details(c: Change, old_size: int | None, new_size: int | None, open_old: Opener, open_new: Opener,
                 users: dict[str, list[tuple[str, list[str]]]]) -> dict:
    """What changed in one file that isn't a Live Set.

    Args:
        c: The change.
        old_size: Its size before (None when it's new).
        new_size: Its size now (None when it's gone).
        open_old: Opens a file as it was (None when it can't be).
        open_new: Opens a file as it is now.
        users: Which tracks play each sample (sample_users), now.

    Returns:
        ``{"summary": one line, "lines": the details}``.
    """
    path, src = c.path, c.from_ or c.path
    ext = os.path.splitext(path)[1].lower()
    kind = KINDS.get(ext, "file")
    lines: list[str] = []
    if c.status == "untracked":
        return {"summary": "Left out by the project's rules now (still in the folder)", "lines": []}
    if c.status == "renamed":
        if _folder(src) == _folder(path):
            lines.append(f"Renamed from {os.path.basename(src)}")
        else:
            lines.append(f"Moved from {_folder(src)} to {_folder(path)}")
        if ext in AUDIO:
            if users.get(path.casefold()):
                lines.append("The Live Sets play it from its new place")
            elif users.get(src.casefold()):
                lines.append("Live Sets still look for it in the old place: Live will show it as missing")
    if ext in AUDIO:
        new = None if c.status == "deleted" else _info(open_new, path)
        old = None if c.status == "added" else _info(open_old, src)
        if c.status == "deleted":
            line = "Removed · was " + _audio_line(old, None, old_size, None) if (old or old_size) else "Removed"
            lines.append(line)
            lines.append(_users_line(users.get(path.casefold(), []), gone=True))
        elif c.status != "renamed" or c.edited:
            line = _audio_line(new, old, new_size, old_size if c.status != "added" else None)
            if c.status == "modified" and old and new and old_size == new_size and \
                    abs(old["seconds"] - new["seconds"]) < 0.005:
                line += " · same length and size: the sound inside changed"
            if line:
                lines.append(line)
            lines.append(_users_line(users.get(path.casefold(), [])))
        return {"summary": lines[0] if lines else kind.capitalize(), "lines": lines}
    if ext in TEXT or kind == "file":
        a = [] if c.status == "added" else _text(open_old, src)
        b = [] if c.status == "deleted" else _text(open_new, path)
        if a is not None and b is not None and (c.status != "renamed" or c.edited):
            hs = text_hunks(a, b, 0)
            changed = [ln for h in hs for ln in h.lines if ln.kind in ("add", "del")]
            added = sum(1 for ln in changed if ln.kind == "add")
            removed = len(changed) - added
            for ln in changed[:MAX_TEXT_LINES]:
                lines.append(("+ " if ln.kind == "add" else "− ") + ln.text)
            if len(changed) > MAX_TEXT_LINES:
                lines.append(f"and {len(changed) - MAX_TEXT_LINES} more lines")
            bits = []
            if added:
                bits.append(f"{added} line{'s' if added != 1 else ''} added")
            if removed:
                bits.append(f"{removed} removed" if added else f"{removed} line{'s' if removed != 1 else ''} removed")
            summary = ", ".join(bits) or "Only spaces or line endings changed"
            if c.status == "renamed":
                summary = f"{lines[0]} · {summary}"
            return {"summary": summary, "lines": lines}
    # Anything else: what it is, and its size.
    what = kind.capitalize()
    if c.status == "deleted":
        what += f" removed (was {size_text(old_size)})" if old_size is not None else " removed"
    elif new_size is not None:
        what += f" · {size_text(new_size)}"
        if old_size is not None and old_size != new_size and c.status != "added":
            what += f", was {size_text(old_size)}"
        elif c.status == "modified":
            what += ", the same size: its content changed"
    if c.status == "renamed" and not c.edited:
        return {"summary": lines[0] if lines else what, "lines": lines}
    return {"summary": what if not lines else f"{lines[0]} · {what}", "lines": lines + [what]}


def set_details(c: Change) -> dict:
    """What changed in a Live Set: its exact lines and a one-line summary."""
    if c.status == "added":
        return {"summary": "New Live Set", "lines": []}
    if c.status == "deleted":
        return {"summary": "Live Set removed", "lines": []}
    if c.status == "renamed" and not c.edited:
        return {"summary": f"Moved from {_folder(c.from_)} to {_folder(c.path)}" if _folder(c.from_) != _folder(c.path)
                else f"Renamed from {os.path.basename(c.from_)}", "lines": []}
    d = c.explained
    if d is None:
        return {"summary": "Changed (it couldn't be read: Live may be saving it)", "lines": []}
    if d.empty():
        return {"summary": "Only Live's view changed (zoom, scroll, what's selected): the music is the same",
                "lines": [], "view_only": True}
    lines = [ln for ln in d.render().split("\n") if ln.strip()]
    return {"summary": summarize([d]) or "Small changes Live made by itself", "set": lines}


def details(changes: list[Change], root: str, old_size: Callable[[str], int | None],
            new_size: Callable[[str], int | None], open_old: Opener, open_new: Opener,
            sets: list[tuple[str, Callable[[], LiveSet | None], tuple]]) -> dict[str, dict]:
    """What changed in each file, by path.

    Args:
        changes: The changes.
        root: The project's folder.
        old_size: A file's size as it was (None: it wasn't there).
        new_size: A file's size now (None: it isn't there).
        open_old: Opens a file as it was.
        open_new: Opens a file as it is now.
        sets: The Live Sets now, for which tracks play each sample (sample_users).

    Returns:
        ``{path: {"summary", "lines", and for a set "set": its exact lines}}``.
    """
    out: dict[str, dict] = {}
    users: dict[str, list[tuple[str, list[str]]]] | None = None
    for c in changes:
        if is_set(c.path):
            out[c.path] = set_details(c)
            continue
        if users is None and os.path.splitext(c.path)[1].lower() in AUDIO:
            users = sample_users(root, sets)
        out[c.path] = file_details(c, old_size(c.from_ or c.path) if c.status != "added" else None,
                                   new_size(c.path) if c.status != "deleted" else None, open_old, open_new,
                                   users or {})
    return out


def for_repo(r, changes: list[Change], old: dict, new: dict | None = None) -> dict[str, dict]:
    """What changed in each file, for a project.

    Args:
        r: The repository.
        changes: The changes.
        old: The older version's files, by path (FileEntry).
        new: The newer version's files, by path; None for the files in the
            project folder now.

    Returns:
        As details() does.
    """
    def old_size(p: str) -> int | None:
        return old[p].size if p in old else None

    def new_size(p: str) -> int | None:
        if new is not None:
            return new[p].size if p in new else None
        try:
            return os.stat(r.abs(p)).st_size
        except OSError:
            return None

    def open_old(p: str) -> BinaryIO | None:
        try:
            return r.open_object(old[p].hash) if p in old and old[p].hash else None
        except OSError:
            return None

    def open_new(p: str) -> BinaryIO | None:
        try:
            if new is not None:
                return r.open_object(new[p].hash) if p in new and new[p].hash else None
            return open(r.abs(p), "rb")
        except OSError:
            return None

    for c in changes:  # (a set compared with no diff made yet: two versions)
        if is_set(c.path) and c.explained is None and (c.status == "modified" or (c.status == "renamed" and c.edited)):
            src = c.from_ or c.path
            if src in old and new is not None and c.path in new:
                _, c.explained = r.stored_set_diffs(old[src].hash, new[c.path].hash)
            elif src in old and new is None:
                _, c.explained = r.working_set_diffs(old[src].hash, c.path)
    sets: list[tuple[str, Callable[[], LiveSet | None], tuple]] = []
    samples = any(os.path.splitext(c.path)[1].lower() in AUDIO for c in changes)
    names = [] if not samples else list(new) if new is not None else _working_sets(r)  # (only to name a sample's tracks)
    for p in names:
        if not is_set(p):
            continue
        if new is not None:
            h = new[p].hash
            sets.append((p, _stored(r, h), ("stored", h)))
        else:
            try:
                st = os.stat(r.abs(p))
            except OSError:
                continue
            sets.append((p, _in_folder(r, p), ("folder", r.abs(p), st.st_size, st.st_mtime_ns)))
    return details(changes, r.root, old_size, new_size, open_old, open_new, sets)


def _working_sets(r) -> list[str]:
    out = []
    for dirpath, dirnames, filenames in os.walk(r.root):
        dirnames[:] = [d for d in dirnames if not d.startswith(".") and d not in ("Backup",)]
        for f in filenames:
            if is_set(f) and not f.startswith("._"):
                out.append(os.path.relpath(os.path.join(dirpath, f), r.root).replace(os.sep, "/"))
    return out


def _stored(r, h: str) -> Callable[[], LiveSet | None]:
    return lambda: _load(lambda: LiveSet.from_gzip(r.read_object(h)))


def _in_folder(r, p: str) -> Callable[[], LiveSet | None]:
    return lambda: _load(lambda: LiveSet.load(r.abs(p)))


def _load(read: Callable[[], LiveSet]) -> LiveSet | None:
    try:
        return read()
    except Exception:  # (a set Live is writing, or one this can't read: its samples' users go unnamed)
        return None
