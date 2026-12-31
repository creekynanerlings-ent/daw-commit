"""Where the set Live has open is on disk, from Live's own log.

A plug-in can't ask Live for its set's path, and Live's window title gives
only the set's name. Live writes a line to its Log.txt for every set it
opens::

    2026-11-02T17:30:41.478199: info: Loading document "/Music/Night Bus Project/Night Bus.als"

so the newest such line for a set of that name says where it is. This is a
hint, never more: the log isn't documented and may change, so anything that
goes wrong here means "not found", and the window still lets you choose the
folder. The log is read only on this computer, and only its end.
"""

from __future__ import annotations

import os
import re
import sys
from collections.abc import Iterable

TAIL_BYTES = 512 * 1024  # how much of the log's end is read, at most
PROJECT_INFO = "Ableton Project Info"

_LOADING = re.compile(r'info: Loading document "(.+\.als)"\s*$', re.IGNORECASE)


def log_dirs() -> list[str]:
    """The folders Live keeps its preferences and log in, one per Live
    version installed (the newest log first is chosen later)."""
    if sys.platform == "win32":  # pragma: no cover - Windows only
        base = os.path.join(os.environ.get("APPDATA", ""), "Ableton")
        sub = "Preferences"
    else:
        base = os.path.expanduser("~/Library/Preferences/Ableton")
        sub = ""
    try:
        names = [n for n in os.listdir(base) if n.startswith("Live ")]
    except OSError:
        return []
    return [os.path.join(base, n, sub) if sub else os.path.join(base, n) for n in names]


def newest_log(dirs: Iterable[str] | None = None) -> str:
    """The Log.txt written last (the running Live's), or ""."""
    best, best_t = "", -1.0
    for d in log_dirs() if dirs is None else dirs:
        p = os.path.join(d, "Log.txt")
        try:
            t = os.stat(p).st_mtime
        except OSError:
            continue
        if t > best_t:
            best, best_t = p, t
    return best


def tail(path: str, limit: int = TAIL_BYTES) -> str:
    """The last limit bytes of a file as text (a first line cut in two
    dropped), or "" when it can't be read."""
    try:
        # (Python opens files for reading without locking them, on Windows too:
        # Live keeps writing its log meanwhile.)
        with open(path, "rb") as f:
            f.seek(0, os.SEEK_END)
            size = f.tell()
            f.seek(max(0, size - limit))
            data = f.read(limit)
    except OSError:
        return ""
    text = data.decode("utf-8", errors="replace")
    if size > limit:
        text = text.split("\n", 1)[1] if "\n" in text else ""
    return text


def loaded_sets(text: str) -> list[str]:
    """The sets Live opened, oldest first, as the log names them."""
    out = []
    for line in text.splitlines():
        m = _LOADING.search(line)
        if m:
            out.append(m.group(1))
    return out


def _is_builtin(path: str) -> bool:
    p = path.replace("\\", "/")
    return "/App-Resources/" in p or "/Resources/Builtin/" in p or p.endswith("/DefaultLiveSet.als")


def project_folder(set_path: str) -> str:
    """The Live project a set belongs to: the nearest folder up that has
    "Ableton Project Info", or the set's own folder."""
    d = os.path.dirname(os.path.abspath(set_path))
    here = d
    for _ in range(4):  # (a set in a subfolder of its project, like VERSIONS/)
        if os.path.isdir(os.path.join(here, PROJECT_INFO)):
            return here
        up = os.path.dirname(here)
        if up == here:
            break
        here = up
    return d


def find(name: str, text: str | None = None) -> dict | None:
    """Where the set Live has open, called name, is.

    Args:
        name: The set's name, as Live's window title shows it (no ".als").
        text: The log's text (read from Live's newest log when None).

    Returns:
        ``{"set": its path, "project": its project folder}`` for the newest
        set of that name Live opened that is still there, or None.
    """
    if not name or name.lower().startswith("untitled"):
        return None
    if text is None:
        log = newest_log()
        text = tail(log) if log else ""
    for path in reversed(loaded_sets(text)):
        if _is_builtin(path):
            continue
        base = re.split(r"[\\/]", path)[-1]
        if os.path.splitext(base)[0].lower() != name.lower():
            continue
        if os.path.isfile(path):  # (only a set that's there: the log says no more than where to look)
            return {"set": os.path.abspath(path), "project": project_folder(path)}
    return None


def status() -> str:
    """For the problem report: whether the log was found and read, without
    any path ("read", "empty", "unreadable" or "not found")."""
    log = newest_log()
    if not log:
        return "not found"
    if not os.access(log, os.R_OK):
        return "unreadable"
    return "read" if loaded_sets(tail(log)) else "empty"
