"""How far a long read of a project's files has got, for the window.

Saving the first version of a big song, or seeing its changes, reads every
file it hasn't read before: gigabytes, from a synced folder too. While that
runs, the engine notes here how many bytes are read so far, and the page
asks (GET /api/progress) to show it.
"""

from __future__ import annotations

import os
import threading
import time
from dataclasses import dataclass

_lock = threading.Lock()
_reading: dict[str, Reading] = {}


@dataclass
class Reading:
    """A read of a project's files that's under way.

    Attributes:
        total: The bytes to read.
        done: The bytes read so far.
        files: The files to read.
        files_done: The files read so far.
        since: When it began (time.monotonic).
    """

    total: int
    done: int = 0
    files: int = 0
    files_done: int = 0
    since: float = 0.0


def _key(root: str) -> str:
    return os.path.normcase(os.path.realpath(root))


def start(root: str, total: int, files: int) -> None:
    """Notes that a project's files are being read.

    Args:
        root: The project's folder.
        total: The bytes to read.
        files: How many files.
    """
    with _lock:
        _reading[_key(root)] = Reading(total, 0, files, 0, time.monotonic())


def add(root: str, n: int) -> None:
    """Adds a file of n bytes to what's been read."""
    with _lock:
        r = _reading.get(_key(root))
        if r is not None:
            r.done += n
            r.files_done += 1


def finish(root: str) -> None:
    """Notes that the read is over."""
    with _lock:
        _reading.pop(_key(root), None)


def get(root: str) -> dict | None:
    """How far the read of a project's files is, or None when none runs.

    Returns:
        ``{"done", "total", "files_done", "files", "seconds"}``: bytes and
        files read so far and in all, and the seconds since it began.
    """
    with _lock:
        r = _reading.get(_key(root))
        if r is None:
            return None
        return {"done": r.done, "total": r.total, "files_done": r.files_done, "files": r.files,
                "seconds": round(time.monotonic() - r.since, 1)}
