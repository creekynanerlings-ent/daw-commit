"""The hand-off that rewrites a project while Live has its set open, with
Live's windows and the opener faked."""

from __future__ import annotations

import os
import threading
import time

import pytest

from dawcommit.platform import livecheck
from dawcommit.server import livehandoff
from dawcommit.server.livehandoff import HandOffError, HandOffs


class FakeLive:
    """Which set Live shows; opening a set changes it (unless it 'cancels')."""

    def __init__(self, showing: str, cancels: bool = False) -> None:
        self.showing = showing
        self.cancels = cancels
        self.opened: list[str] = []
        self.placeholder_up = False

    def open_set(self, root: str) -> str:
        return self.showing

    def shows(self, name: str) -> bool:
        return self.placeholder_up and name == os.path.splitext(livehandoff.PLACEHOLDER)[0]

    def opener(self, path: str) -> None:
        self.opened.append(path)
        if path.endswith(livehandoff.PLACEHOLDER):
            if not self.cancels:
                self.showing = ""
                self.placeholder_up = True
        else:
            self.showing = path.rsplit("/", 1)[-1]


class FakeRun:
    def __init__(self, diff_files=None, ok=True) -> None:
        self.calls: list[list[str]] = []
        self.diff_files = diff_files or []
        self.ok = ok

    def __call__(self, argv: list[str]) -> tuple[int, dict]:
        self.calls.append(argv)
        if argv[2] == "diff":
            return 0, {"ok": True, "result": {"files": self.diff_files}}
        if self.ok:
            return 0, {"ok": True, "result": {"branch": "main"}}
        return 1, {"ok": False, "error": {"code": "unsaved_changes", "message": "commit first"}}


def _setup(tmp_path, monkeypatch, live: FakeLive, run: FakeRun, **kw) -> tuple[HandOffs, str]:
    (tmp_path / "Song.als").write_bytes(b"x")
    monkeypatch.setattr(livecheck, "open_set", live.open_set)
    monkeypatch.setattr(livecheck, "shows", live.shows)
    kw.setdefault("settle", 0.02)
    h = HandOffs(run, opener=live.opener, placeholder=lambda: "/cfg/Switching/" + livehandoff.PLACEHOLDER,
                 tick=0.01, **kw)
    return h, str(tmp_path)


def _wait(h: HandOffs, project: str, timeout: float = 3) -> livehandoff.Job:
    end = time.monotonic() + timeout
    while time.monotonic() < end:
        j = h.get(project)
        if j and j.state not in livehandoff.ACTIVE:
            return j
        time.sleep(0.01)
    raise AssertionError(f"still {h.get(project).state}")


def test_closes_runs_and_reopens(tmp_path, monkeypatch):
    live, run = FakeLive("Song.als"), FakeRun()
    h, root = _setup(tmp_path, monkeypatch, live, run)
    h.start(root, "switch", {"branch": "main"})
    j = _wait(h, root)
    assert j.state == "done" and j.public()["ok"]
    assert live.opened == ["/cfg/Switching/" + livehandoff.PLACEHOLDER, os.path.join(root, "Song.als")]
    assert ["-C", root, "switch", "main"] in run.calls
    # the action ran after Live let go of the set, not before
    assert run.calls.index(["-C", root, "switch", "main"]) > 0


def test_live_keeps_the_set_nothing_runs(tmp_path, monkeypatch):
    """Cancel in Live's save prompt: the set stays; stopping the hand-off
    leaves everything as it was."""
    live, run = FakeLive("Song.als", cancels=True), FakeRun()
    h, root = _setup(tmp_path, monkeypatch, live, run)
    h.start(root, "goto", {"ref": "abc"})
    time.sleep(0.05)
    assert h.get(root).state == "closing"
    assert h.stop(root)
    j = _wait(h, root)
    assert j.state == "cancelled" and "nothing changed" in j.message
    assert run.calls == []
    assert live.opened == ["/cfg/Switching/" + livehandoff.PLACEHOLDER]


def test_gives_up_after_the_timeout(tmp_path, monkeypatch):
    live, run = FakeLive("Song.als", cancels=True), FakeRun()
    h, root = _setup(tmp_path, monkeypatch, live, run, timeout=0.05)
    h.start(root, "switch", {"branch": "main"})
    assert _wait(h, root).state == "cancelled" and run.calls == []


def test_windows_unreadable_refuses(tmp_path, monkeypatch):
    live, run = FakeLive("?"), FakeRun()
    h, root = _setup(tmp_path, monkeypatch, live, run)
    h.start(root, "switch", {"branch": "main"})
    j = _wait(h, root)
    assert j.state == "failed" and "Accessibility" in j.message
    assert run.calls == [] and live.opened == []


def test_set_not_open_just_runs(tmp_path, monkeypatch):
    live, run = FakeLive(""), FakeRun()
    h, root = _setup(tmp_path, monkeypatch, live, run)
    h.start(root, "switch", {"branch": "main"})
    assert _wait(h, root).state == "done"
    assert live.opened == []


def test_puts_back_sets_live_only_resaved(tmp_path, monkeypatch):
    files = [{"path": "Song.als", "kind": "set", "status": "modified", "set_changes": ["(no changes)"]},
             {"path": "Other.als", "kind": "set", "status": "modified", "set_changes": ["tempo: 120 -> 124"]},
             {"path": "a.wav", "kind": "file", "status": "modified"}]
    live, run = FakeLive("Song.als"), FakeRun(diff_files=files)
    h, root = _setup(tmp_path, monkeypatch, live, run)
    h.start(root, "switch", {"branch": "main"})
    _wait(h, root)
    assert ["-C", root, "discard", "--no-keep", "Song.als"] in run.calls  # only the one without a change of its own


def test_action_fails_still_reopens(tmp_path, monkeypatch):
    live, run = FakeLive("Song.als"), FakeRun(ok=False)
    h, root = _setup(tmp_path, monkeypatch, live, run)
    h.start(root, "merge", {"branch": "idea"})
    j = _wait(h, root)
    assert j.state == "failed" and j.message == "commit first"
    assert live.opened[-1] == os.path.join(root, "Song.als")


def test_one_at_a_time(tmp_path, monkeypatch):
    live, run = FakeLive("Song.als", cancels=True), FakeRun()
    h, root = _setup(tmp_path, monkeypatch, live, run)
    h.start(root, "switch", {"branch": "main"})
    with pytest.raises(HandOffError) as e:
        h.start(root, "switch", {"branch": "main"})
    assert e.value.code == "project_busy"
    h.stop(root)
    _wait(h, root)


def test_bad_requests():
    h = HandOffs(FakeRun())
    with pytest.raises(HandOffError):
        h.start("/p", "format-disk", {})
    with pytest.raises(HandOffError):
        h.start("/p", "switch", {})


def test_merge_carries_choices():
    argv = livehandoff.ACTIONS["merge"]({"branch": "idea", "message": "m", "strategy": "ours",
                                         "resolve": {"track:1": "theirs"}})
    assert argv == ["merge", "idea", "-m", "m", "--strategy", "ours", "--resolve", "track:1=theirs"]


def test_undo_carries_choices():
    argv = livehandoff.ACTIONS["undo"]({"ref": "abc123", "resolve": {"Song.als#track:1/Mixer": "theirs"}})
    assert argv == ["undo", "abc123", "--resolve", "Song.als#track:1/Mixer=theirs"]


def test_reopen_target(tmp_path):
    (tmp_path / "A.als").write_bytes(b"x")
    assert livehandoff.reopen_target(str(tmp_path), "A.als").endswith("A.als")
    assert livehandoff.reopen_target(str(tmp_path), "Gone.als").endswith("A.als")  # the only set
    (tmp_path / "B.als").write_bytes(b"x")
    assert livehandoff.reopen_target(str(tmp_path), "Gone.als") == ""  # which one? don't guess


def test_seen_hides_the_outcome(tmp_path, monkeypatch):
    live, run = FakeLive(""), FakeRun()
    h, root = _setup(tmp_path, monkeypatch, live, run)
    h.start(root, "switch", {"branch": "main"})
    _wait(h, root)
    h.seen(root)
    assert h.get(root).seen


class LateSaveLive(FakeLive):
    """Live's window stops showing the set before its save has landed (a
    synced folder): the save comes a moment later, then the placeholder."""

    def __init__(self, root) -> None:
        super().__init__("Song.als")
        self.root = root

    def opener(self, path: str) -> None:
        self.opened.append(path)
        if not path.endswith(livehandoff.PLACEHOLDER):
            self.showing = os.path.basename(path)
            return
        self.showing = ""

        def save() -> None:
            time.sleep(0.15)
            (self.root / "Song.als").write_bytes(b"saved by Live")
            time.sleep(0.1)
            (self.root / "Song.als").write_bytes(b"saved by Live, finished")
            self.placeholder_up = True

        threading.Thread(target=save, daemon=True).start()


def test_waits_for_live_to_finish_saving(tmp_path, monkeypatch):
    """Found in Live: a merge ran while Live's save of the closed set was
    still on its way and was written over 3 s later."""
    live = LateSaveLive(tmp_path)
    seen = []

    def run(argv):
        if argv[2] != "diff":
            seen.append((tmp_path / "Song.als").read_bytes())
        return 0, {"ok": True, "result": {"files": []}}

    h, root = _setup(tmp_path, monkeypatch, live, FakeRun(), settle=0.1)
    h.run = run
    h.start(root, "merge", {"branch": "idea"})
    assert _wait(h, root).state == "done"
    assert seen == [b"saved by Live, finished"]


# --- before the hand-off: what to warn about (ahead) ---

def _with_daw_commit(repo) -> None:
    """Renames the set's plug-in to DAW Commit, as if it were on a track."""
    from dawcommit.als.als import LiveSet
    p = repo.abs("Song.als")
    s = LiveSet.load(p)
    for info in s.root.iter("Vst3PluginInfo"):
        info.need("Name").set("Value", livehandoff.PLUGIN_NAME)
    s.save(p)


def test_ahead_says_when_the_window_wont_come_back(repo, monkeypatch):
    before = repo.snapshot("before the plug-in").id
    _with_daw_commit(repo)
    repo.snapshot("with the plug-in")
    monkeypatch.setattr(livecheck, "open_set", lambda root: "Song.als")
    gone = livehandoff.ahead(repo.root, "goto", {"ref": before}, live="12.3.1")
    assert gone["set"] == "Song.als" and gone["window_gone"] is True
    assert livehandoff.ahead(repo.root, "goto", {"ref": "latest"}, live="12.3.1")["window_gone"] is False
    assert livehandoff.ahead(repo.root, "bring", {}, live="12.3.1")["window_gone"] is False  # (the set stays)


def test_ahead_says_when_live_will_want_save_as(repo, monkeypatch):
    monkeypatch.setattr(livecheck, "open_set", lambda root: "Song.als")
    saved = livehandoff.ahead(repo.root, "switch", {"branch": "main"}, live="12.4.17")["saved_with"]
    assert saved.startswith("Ableton Live 12.")
    x, y = livehandoff._version(saved)[:2]
    assert livehandoff.ahead(repo.root, "switch", {}, live=f"{x}.{y + 1}")["older"] is True
    assert livehandoff.ahead(repo.root, "switch", {}, live=f"{x}.{y}.99")["older"] is False  # (a fix release saves over it)
    assert livehandoff.ahead(repo.root, "switch", {}, live="")["older"] is False  # (Live's version unknown: no warning)


def test_ahead_with_the_set_closed_says_nothing(repo, monkeypatch):
    monkeypatch.setattr(livecheck, "open_set", lambda root: "")
    assert livehandoff.ahead(repo.root, "goto", {"ref": "latest"}) == {
        "set": "", "saved_with": "", "live": "", "older": False, "window_gone": False}


def test_running_live_from_the_log_folder(tmp_path, monkeypatch):
    from dawcommit.platform import livelog
    monkeypatch.setattr(livelog, "newest_log", lambda: str(tmp_path / "Live 12.4.17" / "Log.txt"))
    assert livehandoff.running_live() == "12.4.17"
    # (Windows: ...\\Live 12.4.17\\Preferences\\Log.txt)
    monkeypatch.setattr(livelog, "newest_log", lambda: str(tmp_path / "Ableton" / "Live 12.4.17" / "Preferences" / "Log.txt"))
    assert livehandoff.running_live() == "12.4.17"
    monkeypatch.setattr(livelog, "newest_log", lambda: "")
    assert livehandoff.running_live() == ""


# --- Cancel in Live's save question, from Live's log (cancel_watch) ---

def _log_line(log, text: str) -> None:
    with open(log, "a") as f:
        f.write(f"2027-01-01T14:50:11.589970: info: {text}\n")


def test_cancel_watch_sees_cancel_in_lives_log(tmp_path):
    log = tmp_path / "Log.txt"
    _log_line(log, "Exception: products/live/Live/UiWidgets/Src/MessageBox.cpp:679: silent exception thrown")  # (before: not this one)
    said = livehandoff.cancel_watch(str(log), grace=0)
    assert said() is False
    _log_line(log, "Exception: products/live/Live/UiWidgets/Src/MessageBox.cpp:679: silent exception thrown")
    assert said() is True


def test_cancel_watch_waits_for_live_to_let_go_after_another_answer(tmp_path):
    # (Save or Don't Save may log a message box too, then Live lets the set go)
    log = tmp_path / "Log.txt"
    log.write_text("")
    said = livehandoff.cancel_watch(str(log), grace=60)
    _log_line(log, "Exception: products/live/Live/UiWidgets/Src/MessageBox.cpp:679: silent exception thrown")
    assert said() is False  # (not yet: Live may still let go)
    _log_line(log, "Default App: Begin ExchangeDocument")
    assert said() is False


def test_cancel_watch_reads_past_a_long_log(tmp_path):
    log = tmp_path / "Log.txt"
    log.write_text("")
    said = livehandoff.cancel_watch(str(log), grace=0)
    _log_line(log, "x" * 400_000)
    _log_line(log, "Exception: products/live/Live/UiWidgets/Src/MessageBox.cpp:679: silent exception thrown")
    assert said() is True


def test_cancel_watch_ignores_a_box_after_live_let_go(tmp_path):
    log = tmp_path / "Log.txt"
    log.write_text("")
    said = livehandoff.cancel_watch(str(log), grace=0)
    _log_line(log, "Default App: Begin ExchangeDocument")
    _log_line(log, "Exception: products/live/Live/UiWidgets/Src/MessageBox.cpp:679: silent exception thrown")
    assert said() is False


def test_cancel_watch_without_a_log_never_says_so(tmp_path):
    assert livehandoff.cancel_watch(str(tmp_path / "nope.txt"))() is False
    assert livehandoff.cancel_watch("")() is False


def test_cancel_in_live_ends_the_wait_at_once(tmp_path, monkeypatch):
    live, run = FakeLive("Song.als", cancels=True), FakeRun()
    h, root = _setup(tmp_path, monkeypatch, live, run, said_cancel=lambda: (lambda: True))
    h.start(root, "switch", {"branch": "idea"})
    j = _wait(h, root, timeout=1)
    assert j.state == "cancelled" and "nothing changed" in j.message
    assert run.calls == []



def test_ahead_reads_the_parked_set_that_comes_back(repo, monkeypatch):
    """Going back to the latest brings its parked changes back: DAW Commit
    added there since the last version comes back too, and so does the window."""
    older = repo.snapshot("before the plug-in").id
    with open(repo.abs("notes.txt"), "w") as f:
        f.write("a second version\n")
    repo.snapshot("still before")
    _with_daw_commit(repo)  # (added, not saved as a version)
    repo.goto(older, False)  # (parks it at main's latest)
    monkeypatch.setattr(livecheck, "open_set", lambda root: "Song.als")
    assert repo.parked_at("main", "") is not None
    assert livehandoff.ahead(repo.root, "goto", {"ref": "latest"}, live="")["window_gone"] is False
    repo.drop_parked(repo.parked_at("main", ""))
    assert livehandoff.ahead(repo.root, "goto", {"ref": "latest"}, live="")["window_gone"] is True
