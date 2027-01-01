"""Rewriting a project's files while Live has one of its sets open (from the
plug-in, which lives inside that set).

Live keeps the open set in memory and would save it over rewritten files, and
nothing outside Live can make it load the files again in place. So the engine
(which outlives the set) hands off:

1. opens a blank placeholder set in the running Live: if the project's set
   has unsaved edits, Live itself asks whether to save them, before anything
   is rewritten (Cancel keeps the set; the hand-off then waits until stopped);
2. waits until Live no longer shows a set of the project, then until it shows
   the placeholder and the project's sets have stopped changing: Live can
   still be writing the set it closed (a save to a synced folder lands
   seconds later) and would write over what the action did;
3. puts back sets Live saved with no change of their own (Live re-saves its
   internal ids, so its prompt shows up even without edits), then runs the
   action as the command line does (parking, relinking, conflicts unchanged);
4. opens the set again, and keeps the outcome for the page.
"""

from __future__ import annotations

import glob
import os
import re
import shutil
import sys
import threading
import time
from dataclasses import dataclass, field
from typing import Callable

from ..platform import livecheck, opening
from ..project import settle

PLACEHOLDER = "DAW Commit – switching.als"
# Seconds the project's sets must stay unchanged before the action runs.
SETTLE = 3.0

# What the page may ask for, and the command it runs.
ACTIONS = {
    "switch": lambda b: ["switch", _need(b, "branch")],
    "goto": lambda b: ["goto", _need(b, "ref")],
    "merge": lambda b: ["merge", _need(b, "branch"), *(["-m", str(b["message"])] if b.get("message") else []),
                        *_resolutions(b)],
    "undo": lambda b: ["undo", _need(b, "ref"), *(["-m", str(b["message"])] if b.get("message") else []),
                       *_resolutions(b)],
    "parked": lambda b: ["parked", _need(b, "op"), _need(b, "place")],
    "discard": lambda b: ["discard", *(["--undo"] if b.get("undo") else []), *[str(p) for p in b.get("paths", [])],
                          *(["--all"] if b.get("all") else [])],
    "restore": lambda b: ["restore", "--", _need(b, "ref"), *[str(p) for p in b.get("paths", [])]],
    "bring": lambda b: ["bring", *(["--keep-both"] if b.get("keep_both") else []), "--", _need(b, "ref"), _need(b, "set"),
                        _need(b, "track")],
    "branch": lambda b: ["branch", _need(b, "op"), _need(b, "name"), *(["--from", str(b["from"])] if b.get("from") else [])],
}

ACTIVE = ("closing", "working", "reopening")


class HandOffError(Exception):
    """A hand-off that can't start or can't go on.

    Attributes:
        code: The error code for the page (``usage``, ``project_busy``, ...).
    """
    def __init__(self, code: str, message: str) -> None:
        super().__init__(message)
        self.code = code


def _need(b: dict, k: str) -> str:
    """A required string field of a request body.

    Raises:
        HandOffError: It's missing or empty.
    """
    v = b.get(k)
    if not isinstance(v, str) or not v:
        raise HandOffError("usage", f"{k} is required")
    return v


def _resolutions(b: dict) -> list[str]:
    """The ``--strategy`` and ``--resolve`` arguments from a request body."""
    out: list[str] = []
    if b.get("strategy"):
        out += ["--strategy", str(b["strategy"])]
    for k, v in (b.get("resolve") or {}).items():
        out += ["--resolve", f"{k}={v}"]
    return out


@dataclass
class Job:
    """One action handed over to Live: Live closes the set, the action runs, Live reopens it.

    Attributes:
        project: The project folder.
        action: What the page asked for (``switch``, ``merge``, ...).
        argv: The ``dcm`` command it runs.
        state: ``closing``, ``working``, ``reopening``, ``done``, ``failed`` or
            ``cancelled``.
        set: The project's set Live had open.
        result: The command's JSON, once it ran.
        message: What to tell the person, if anything.
        seen: The page has shown the outcome.
    """
    project: str
    action: str
    argv: list[str]
    state: str = "closing"  # closing, working, reopening, done, failed, cancelled
    set: str = ""  # the project's set Live had open
    result: dict | None = None  # the command's JSON
    message: str = ""
    seen: bool = False  # the page has shown the outcome
    stop: threading.Event = field(default_factory=threading.Event)

    def public(self) -> dict:
        """The job's state as the page reads it (GET /api/live-action)."""
        return {"action": self.action, "state": self.state, "set": self.set, "message": self.message,
                "ok": self.state == "done" and bool(self.result and self.result.get("ok")),
                "result": self.result}


class HandOffs:
    """One hand-off at a time per project; its outcome until the page read it."""

    def __init__(self, run: Callable[[list[str]], tuple[int, dict]], opener: Callable[[str], None] | None = None,
                 placeholder: Callable[[], str] | None = None, timeout: float = 300, tick: float = 0.5,
                 settle: float | None = None, said_cancel: Callable[[], Callable[[], bool]] | None = None) -> None:
        self.run = run
        self._said_cancel = said_cancel  # None: from Live's log (cancel_watch)
        self._opener = opener
        self._placeholder = placeholder
        self.timeout = timeout
        self.tick = tick
        self.settle = settle  # None: SETTLE
        self.jobs: dict[str, Job] = {}
        self.lock = threading.Lock()

    def start(self, project: str, action: str, body: dict) -> Job:
        """Starts handing an action over to Live, in a thread.

        Args:
            project: The project folder.
            action: One of ACTIONS.
            body: The request's fields for that action.

        Returns:
            The job (state ``closing``).

        Raises:
            HandOffError: The action is unknown or a field is missing, or a
                hand-off of this project is already running.
        """
        if action not in ACTIONS:
            raise HandOffError("usage", f"unknown action {action!r}")
        argv = ACTIONS[action](body)
        with self.lock:
            old = self.jobs.get(project)
            if old and old.state in ACTIVE:
                raise HandOffError("project_busy", "DAW Commit is already handing this project over to Live")
            job = self.jobs[project] = Job(project, action, argv)
        threading.Thread(target=self._go, args=(job,), daemon=True).start()
        return job

    def opener(self, path: str) -> None:
        """Opens a set in the running Live (tests swap it out)."""
        (self._opener or open_in_live)(path)

    def placeholder(self) -> str:
        """The path of the blank placeholder set, made if needed (tests swap it out)."""
        return (self._placeholder or make_placeholder)()

    def get(self, project: str) -> Job | None:
        """The project's latest hand-off, or None."""
        return self.jobs.get(project)

    def seen(self, project: str) -> None:
        """Marks a finished hand-off's outcome as shown on the page."""
        j = self.jobs.get(project)
        if j and j.state not in ACTIVE:
            j.seen = True

    def stop(self, project: str) -> bool:
        """Stops a hand-off still waiting for Live to let go of the set."""
        j = self.jobs.get(project)
        if not j or j.state != "closing":
            return False
        j.stop.set()
        return True

    # --- the hand-off ---

    def _go(self, job: Job) -> None:
        """Runs a hand-off's steps; any error fails the job with its message."""
        try:
            self._steps(job)
        except HandOffError as e:
            job.state, job.message = "failed", str(e)
        except Exception as e:  # pragma: no cover - reported to the page, not lost
            job.state, job.message = "failed", f"{type(e).__name__}: {e}"

    def _steps(self, job: Job) -> None:
        """The hand-off's steps (see the module docstring).

        Opens the placeholder so Live closes the project's set, waits for that and
        for the files to settle, puts back sets Live only re-saved, runs the
        command, then opens the set again. If Live keeps the set open (Cancel), the
        job is cancelled and nothing changes.

        Args:
            job: The job; its state and outcome are set as it goes.
        """
        root = job.project
        job.set = livecheck.open_set(root)
        if job.set == "?":
            job.state = "failed"
            job.message = ("DAW Commit can't tell which set Live has open (it may need Accessibility "
                           "permission in System Settings), so it can't close it safely.")
            return
        if job.set:
            cancelled = (self._said_cancel or cancel_watch)()
            self.opener(self.placeholder())
            deadline = time.monotonic() + self.timeout
            while livecheck.open_set(root) not in ("",):
                if job.stop.is_set() or time.monotonic() > deadline or cancelled():
                    job.state = "cancelled"
                    job.message = "Live kept the set open: nothing changed."
                    return
                time.sleep(self.tick)
            self._settled(root, job)
        job.state = "working"
        self._put_back_resaved(root)
        _, job.result = self.run(["-C", root, *job.argv])
        if not job.result.get("ok"):
            job.message = job.result.get("error", {}).get("message", "it didn't work")
        if job.set:
            job.state = "reopening"
            again = reopen_target(root, job.set)
            if again:
                self.opener(again)
            elif not job.message:
                job.message = f"{job.set} isn't in this version: open a set of the project in Live."
        job.state = "done" if job.result.get("ok") else "failed"

    def _settled(self, root: str, job: Job) -> None:
        """Waits until Live shows the placeholder (it opens it once done
        with the set it closed) and the project's sets haven't changed for
        `settle` seconds. Found in Live: a set saved to Google Drive landed
        3 s after its window was gone, over a merge's result."""
        stem = os.path.splitext(PLACEHOLDER)[0]
        deadline = time.monotonic() + min(self.timeout, 60)
        while not livecheck.shows(stem) and time.monotonic() < deadline and not job.stop.is_set():
            time.sleep(self.tick)
        quiet = SETTLE if self.settle is None else self.settle
        settle.wait_still(root, quiet, min(self.timeout, 60), tick=self.tick, watch=True)

    def _put_back_resaved(self, root: str) -> None:
        """Sets Live saved without a change of their own (it rewrites its
        internal ids on every save): back to their committed version, so
        they aren't parked or block a merge."""
        _, env = self.run(["-C", root, "diff"])
        if not env.get("ok"):
            return
        same = [f["path"] for f in env.get("result", {}).get("files", [])
                if f.get("kind") == "set" and f.get("status") == "modified"
                and f.get("set_changes") == ["(no changes)"]]
        if same:
            self.run(["-C", root, "discard", "--no-keep", *same])


PLUGIN_NAME = "DAW Commit"  # as the set names the plug-in (Vst3PluginInfo Name)
_LIVE_VERSION = re.compile(r"(\d+)\.(\d+)(?:\.(\d+))?")


def _version(text: str) -> tuple[int, ...]:
    """The numbers in "Ableton Live 12.3.1" or "Live 12.4" ((12, 3, 1), (12, 4, 0)); () if none."""
    m = _LIVE_VERSION.search(text or "")
    return tuple(int(x or 0) for x in m.groups()) if m else ()


def running_live() -> str:
    """The running Live's version ("12.4.17"), from the folder its newest log is in; "" if unknown."""
    from ..platform import livelog
    log = livelog.newest_log()
    # (the folder named for Live: ".../Live 12.4.17/Log.txt" on a Mac,
    # "...\\Live 12.4.17\\Preferences\\Log.txt" on Windows)
    parts = os.path.normpath(os.path.dirname(log)).replace("\\", "/").split("/") if log else []
    v = next((x for x in (_version(p) for p in reversed(parts) if p.lower().startswith("live ")) if x), ())
    return ".".join(map(str, v)) if v else ""


def ahead(root: str, action: str, body: dict, live: str | None = None) -> dict:
    """What a musician should know before Live closes the set for an action.

    Args:
        root: The project folder.
        action: One of ACTIONS.
        body: The action's fields (``branch`` for switch, ``ref`` for goto).
        live: The running Live's version (tests give it; None: from its log).

    Returns:
        ``{"set", "saved_with", "live", "older", "window_gone"}``: the open
        set, the Live that last saved it, the running Live, ``older`` when
        that Live is older in its first two numbers (Live then won't save over
        the set and offers Save As…), and ``window_gone`` when the set in the
        version it goes to has no DAW Commit on any track (the window closes
        with the set and doesn't come back).
    """
    from ..als.als import LiveSet, creator_of
    name = livecheck.open_set(root)
    set_ = "" if name == "?" else name
    res: dict = {"set": set_, "saved_with": "", "live": "", "older": False, "window_gone": False}
    if not set_:
        return res
    try:
        res["saved_with"] = creator_of(os.path.join(root, set_))
    except Exception:
        pass
    res["live"] = running_live() if live is None else live
    was, now = _version(res["saved_with"]), _version(res["live"])
    res["older"] = bool(was and now and was[:2] < now[:2])
    ref = str(body.get("branch") or body.get("ref") or "") if action in ("switch", "goto") else ""
    if ref:
        try:
            from ..project import Repo
            r = Repo.open(root)
            id, branch = (r.latest(), r.branch_name()) if ref == "latest" else r.resolve_version_or_branch(ref)
            if action == "goto":
                branch = r.branch_name()
            at = "" if id == (r.latest() if action == "goto" else r.branch_heads().get(branch, "")) else id
            # (changes parked there come back with it: their set is the one Live opens)
            back = r.parked_at(branch, at)
            f = r.load(back["version"] if back else id).file_map().get(set_)
            if f is not None:
                s = LiveSet.from_gzip(r.read_object(f.hash))
                res["window_gone"] = not any(p.name == PLUGIN_NAME for p in s.plugin_refs())
        except Exception:
            pass  # (only a warning: nothing lost by not giving it)
    return res


_CLOSED_A_BOX = "MessageBox.cpp:679: silent exception"  # Live's log, when its save question is closed with Cancel
# How long after that line Live must still not have let go of the set: the
# other answers (Save, Don't Save) may log a message-box line too, then let go.
_CANCEL_GRACE = 2.0
_LET_GO = "Begin ExchangeDocument"  # Live's log, when it lets the set go for another


def cancel_watch(log: str | None = None, grace: float = _CANCEL_GRACE) -> Callable[[], bool]:
    """Watches Live's log from now on: the function it gives says whether
    Live's save question was closed with Cancel (a message-box line, with no
    set let go before it). A hint from an undocumented log, like livelog's:
    when it can't tell, it never says so, and Stop or the timeout still end
    the wait. Wrong, it only ends a hand-off with nothing changed."""
    from ..platform import livelog
    path = livelog.newest_log() if log is None else log
    try:
        start = os.path.getsize(path) if path else -1
    except OSError:
        start = -1
    if start < 0:
        return lambda: False
    seen_at: list[float] = []  # when the message-box line was first seen

    def said() -> bool:
        try:
            with open(path, "rb") as f:
                f.seek(start)
                text = f.read().decode("utf-8", errors="replace")  # (to the end: what Live logged since)
        except OSError:
            return False
        box, go = text.find(_CLOSED_A_BOX), text.find(_LET_GO)
        if box < 0 or 0 <= go:
            return False  # (no answer yet, or Live let the set go: not Cancel)
        if not seen_at:
            seen_at.append(time.monotonic())
        return time.monotonic() - seen_at[0] >= grace
    return said


def reopen_target(root: str, was: str) -> str:
    """The set to open again: the one that was open, else the project's only set."""
    if os.path.isfile(os.path.join(root, was)):
        return os.path.join(root, was)
    sets = glob.glob(os.path.join(glob.escape(root), "*.als"))
    return sets[0] if len(sets) == 1 else ""


def live_app() -> str:
    """The running Live: its .app on macOS, its .exe on Windows ("" if none)."""
    import psutil

    for pid in livecheck.live_pids():
        try:
            exe = psutil.Process(pid).exe()
        except (psutil.Error, OSError):  # pragma: no cover - gone, or not ours to read
            continue
        if sys.platform == "darwin" and ".app/" in exe:
            return exe[: exe.index(".app/") + 4]
        return exe
    return ""


def make_placeholder() -> str:
    """A blank set to move Live to: Live's own default set, copied (fresh,
    unmodified each time) next to the app's settings."""
    from . import registry

    app = live_app()
    found = ""
    if app:
        base = os.path.dirname(app) if app.lower().endswith(".exe") else app
        known = [os.path.join(base, "Contents", "App-Resources", "Builtin", "Templates", "DefaultLiveSet.als"),
                 os.path.join(base, "Resources", "Builtin", "Templates", "DefaultLiveSet.als"),
                 os.path.join(os.path.dirname(base), "Resources", "Builtin", "Templates", "DefaultLiveSet.als")]
        found = next((k for k in known if os.path.isfile(k)), "")
        if not found:  # (another layout: look, once)
            hits = glob.glob(os.path.join(glob.escape(base), "**", "DefaultLiveSet.als"), recursive=True)
            found = hits[0] if hits else ""
    if not found:
        raise HandOffError("error", "Live's blank set wasn't found, so Live can't be moved off the set")
    folder = os.path.join(registry.config_dir(), "Switching")
    os.makedirs(folder, exist_ok=True)
    target = os.path.join(folder, PLACEHOLDER)
    shutil.copyfile(found, target)
    return target


def open_in_live(path: str) -> None:  # pragma: no cover - opens a set in Live
    """Opens a set in the Live that is running (not whichever Live the system
    would pick)."""
    opening.open_path(path, live_app())
