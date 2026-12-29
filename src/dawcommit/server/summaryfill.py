"""The engine works out version summaries in the background.

A search reads only what's in each project's summaries cache
(project/summaries.py), so the engine fills it once a project's history is
looked at: one project at a time, newest versions first. The work runs as
``dcm summaries`` in a child process at the lowest priority, not in the
engine itself: reading a big set takes seconds of Python, and in the
engine's own process that would hold up every request meanwhile (a save
took 75% longer). The child never takes the project's lock (it only reads
the history and writes the cache), and it's stopped if the engine stops.
"""

from __future__ import annotations

import atexit
import os
import subprocess
import sys
import threading
import time
from collections.abc import Callable

IDLE_STEP = 0.2  # how often to look again while requests are being answered


class Filler:
    """Fills projects' summaries caches in one background thread.

    Args:
        active: How many requests are being answered right now.
    """

    def __init__(self, active: Callable[[], int] = lambda: 0) -> None:
        self.active = active
        self._child: subprocess.Popen | None = None
        self._wanted: dict[str, None] = {}  # projects to fill, oldest asked first
        self._lock = threading.Lock()
        self._wake = threading.Event()
        self._thread: threading.Thread | None = None
        self.working = ""  # the project being filled now ("" when none)

    def want(self, project: str) -> None:
        """Fills this project's cache soon (nothing when it's wanted already)."""
        with self._lock:
            self._wanted[project] = None
            if self._thread is None:
                self._thread = threading.Thread(target=self._run, name="summaries", daemon=True)
                self._thread.start()
        self._wake.set()

    def idle(self) -> bool:
        """True when nothing is wanted or being filled."""
        with self._lock:
            return not self._wanted and not self.working

    def fill(self, project: str) -> None:
        """Fills one project's cache now: once no request is being answered,
        runs ``dcm summaries`` for it, at the lowest priority, and waits."""
        while self.active():
            time.sleep(IDLE_STEP)
        flags = (getattr(subprocess, "IDLE_PRIORITY_CLASS", 0) | getattr(subprocess, "CREATE_NO_WINDOW", 0)
                 if sys.platform == "win32" else 0)
        child = subprocess.Popen([*dcm_command(), "-C", project, "summaries", "--json"],
                                 stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE,
                                 creationflags=flags)
        self._child = child
        if sys.platform != "win32":  # (Windows: its priority class, above)
            try:
                os.setpriority(os.PRIO_PROCESS, child.pid, 19)  # (the lowest: Live and the engine come first)
            except OSError:  # pragma: no cover - it ended already
                pass
        _, err = child.communicate()
        self._child = None
        if child.returncode:
            raise RuntimeError(err.decode(errors="replace").strip() or f"exit {child.returncode}")

    def stop(self) -> None:
        """Stops the child working now, if any (what it saved is kept)."""
        child = self._child
        if child is not None and child.poll() is None:
            child.kill()

    def _run(self) -> None:
        atexit.register(self.stop)  # (the engine is stopping: so is the work)
        while True:
            self._wake.wait()
            with self._lock:
                if not self._wanted:
                    self._wake.clear()
                    continue
                project = next(iter(self._wanted))
                del self._wanted[project]
                self.working = project
            try:
                self.fill(project)
            except Exception as e:  # (a cache: a project gone, unreadable or mid-change is tried again next time)
                print(f"summaries: {project}: {e}", file=sys.stderr, flush=True)
            finally:
                with self._lock:
                    self.working = ""


def dcm_command() -> list[str]:
    """How to run dcm: the engine's own program (frozen), or this Python."""
    if getattr(sys, "frozen", False):  # pragma: no cover - the installed engine
        return [sys.executable]
    return [sys.executable, "-c", "import sys; from dawcommit.cli.main import main; sys.exit(main())"]
