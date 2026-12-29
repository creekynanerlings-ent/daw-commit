"""The engine's background filling of version summaries."""

from __future__ import annotations

import io
import os
import shutil
import threading
import time

from dawcommit.server.summaryfill import Filler

from ...conftest import LIVE, write


def _history(repo, n=3):
    shutil.copy(LIVE / "Split-A.als", os.path.join(repo.root, "Song.als"))
    repo.snapshot("one")
    shutil.copy(LIVE / "Split-B.als", os.path.join(repo.root, "Song.als"))
    repo.snapshot("two")
    for i in range(n):
        write(repo.root, "notes.txt", str(i))
        repo.snapshot(f"note {i}")


def _wait(f: Filler, timeout=60.0) -> None:
    end = time.monotonic() + timeout
    while not f.idle():
        assert time.monotonic() < end, "the filler never finished"
        time.sleep(0.05)


def test_it_fills_every_version_in_the_background(repo):
    _history(repo)
    f = Filler()
    f.want(repo.root)
    _wait(f)
    assert len(repo.summaries()) == 5 and repo.unsummarized() == []
    f.want(repo.root)  # (again: nothing left to do)
    _wait(f)


def test_it_waits_while_a_request_is_answered(repo):
    _history(repo)
    busy = threading.Event()
    busy.set()
    f = Filler(lambda: 1 if busy.is_set() else 0)
    f.want(repo.root)
    time.sleep(0.6)
    assert repo.summaries() == {} and not f.idle()  # (a request all along: nothing worked out)
    busy.clear()
    _wait(f)
    assert len(repo.summaries()) == 5


def test_a_broken_project_does_not_stop_it(repo, tmp_path, capsys):
    _history(repo, 1)
    f = Filler()
    f.want(str(tmp_path / "gone"))
    f.want(repo.root)
    _wait(f)
    assert len(repo.summaries()) == 3
    assert "gone" in capsys.readouterr().err


def test_the_work_never_holds_the_project_lock(repo):
    from dawcommit.cli import main as climain

    _history(repo)
    release = repo.lock(0, "save")  # (a command working on the project all along)
    try:
        assert climain.main(["-C", repo.root, "summaries", "--json"], stdout=io.StringIO()) == 0
    finally:
        release()
    assert len(repo.summaries()) == 5
    f = Filler()
    f.want(repo.root)
    release = repo.lock(0, "save")
    try:
        assert repo.lock_holder()["command"] == "save"  # (the filler took nothing)
    finally:
        release()
    _wait(f)
