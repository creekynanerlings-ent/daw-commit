"""The engine works out version summaries in the background.

A search reads only what's in each project's summaries cache
(project/summaries.py), so the engine fills it while nothing else is
going on: one project at a time, newest versions first. It never takes the
project's lock (it only reads the history and writes the cache), and it
stops between versions whenever a request is being answered, so it never
keeps the page or the plug-in waiting longer than one version takes.
"""

from __future__ import annotations

import sys
import threading
import time
from collections.abc import Callable

from ..project import Repo
from ..project.summaries import BATCH_SECONDS

IDLE_STEP = 0.2  # how often to look again while requests are being answered


class Filler:
    """Fills projects' summaries caches in one background thread.

    Args:
        active: How many requests are being answered right now.
    """

    def __init__(self, active: Callable[[], int] = lambda: 0) -> None:
        self.active = active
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

    def fill(self, project: str) -> int:
        """Fills one project's cache now, pausing while requests are answered.

        Returns:
            How many versions were summarized.
        """
        r = Repo.open(project)
        cache = r.summary_cache()
        ids = r.unsummarized(cache)
        done = 0
        while ids:
            while self.active():
                time.sleep(IDLE_STEP)
            done += r.summarize_versions(ids, cache=cache, budget=BATCH_SECONDS, stop=lambda: self.active() > 0)
            ids = [i for i in ids if i not in cache.summaries]
        return done

    def _run(self) -> None:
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
