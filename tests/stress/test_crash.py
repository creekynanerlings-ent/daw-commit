"""Stopping the engine part-way through saving, switching, merging and
discarding (a crash, or a power cut), at every step of its disk work or a
spread of them, loses nothing: the project still checks out, and the
change not saved as a version is still there (SQLite's crash tests do the
same, step by step)."""

from __future__ import annotations

import os
import subprocess
import sys

import pytest

from . import project
from .faults import Crash, Faults, points, steps
from .project import check_sound, dcm, must

# (name, command, what to check after)
ACTIONS = {
    "save": ["commit", "-m", "Notes"],
    "switch": ["switch", "idea"],
    "merge": ["merge", "idea"],
    "discard": ["discard"],
    "tag": ["tag", "HEAD", "Master"],
    "star": ["star", "HEAD"],
    "hide": ["hide", "HEAD~1"],
    "restore": ["restore", "HEAD", "notes.txt"],
    "bring": ["bring", "idea", "Song.als", "16"],  # (a track only the idea branch's set has)
    "branch-kind": ["branch", "new", "mix/warmer"],  # (a branch with a kind: a file in a folder)
    "summaries": ["summaries"],
    "task": ["task", "add", "new bridge"],
    "task-move": ["task", "move", "3", "1"],
    "task-stage": ["task", "stage", "2", "Mixing"],
    "notion-task": ["task", "add", "new bridge"],  # (the song linked to Notion: the task is queued to go too)
    "rename-milestone": ["milestones", "rename", "Master", "Final"],  # (in every song on the list)
    "rename-stage": ["stages", "rename", "Mixing", "Mix down"],
}

MOST = 30  # points tried per action (all with DCM_STRESS=full)


@pytest.fixture(scope="module")
def template(tmp_path_factory):
    if not project.LIVE.exists():
        pytest.skip("upstream/r3v submodule not checked out")
    return project.make(str(tmp_path_factory.mktemp("template")))


def _prepare(template, root, action):
    p = project.copy(template, root)
    if action == "merge":
        must(p, "commit", "-m", "Notes")  # (merging with nothing unsaved)
    if action == "notion-task":
        project.link_notion(p)
    if action in ("task-move", "task-stage"):
        for t in ("one", "two", "three"):
            must(p, "task", "add", t)
    if action.startswith("rename-"):
        project.listed_with_labels(p)
    return p


def _after(p, action):
    check_sound(p)
    if action != "merge":
        project.unsaved_kept(p)
    check_sound(p)
    # It can go on: the action again (or the next one) works.
    if action == "save":
        code, _ = dcm(p, "commit", "-m", "Notes")
        assert code == 0 or dcm(p, "status")[1]["result"]["changes"] == []
    elif action == "merge":
        must(p, "merge", "idea")
    elif action == "tag":
        must(p, "tag", "HEAD", "Master")
        assert "Master" in must(p, "note", "HEAD")["result"]["tags"]
    elif action in ("star", "hide"):
        must(p, *ACTIONS[action])
        ref = ACTIONS[action][1]
        assert must(p, "note", ref)["result"]["star" if action == "star" else "hidden"] is True
    elif action == "restore":
        must(p, *ACTIONS[action])
        assert project.read(p, "notes.txt") != project.UNSAVED
        must(p, "discard", "--undo")
        assert project.read(p, "notes.txt") == project.UNSAVED
    elif action == "bring":  # (the set as it was or with the track: whole either way, and Live can open it)
        from dawcommit.als.als import LiveSet
        from dawcommit.als.validate import validate

        s = LiveSet.load(os.path.join(p, "Song.als"))
        assert validate(s) == []
        must(p, *ACTIONS[action])
        assert "16" in LiveSet.load(os.path.join(p, "Song.als")).track_by_id()
    elif action == "branch-kind":  # (there or not, never half; and it can go on)
        if "mix/warmer" not in [b["name"] for b in must(p, "branch")["result"]["branches"]]:
            must(p, *ACTIONS[action])
        must(p, "switch", "mix/warmer")
    elif action == "task":  # (added once, or not at all; and the list is whole)
        texts = [t["text"] for t in must(p, "task")["result"]["tasks"]]
        assert texts in ([], ["new bridge"]), texts
        must(p, "task", "add", "new bridge")
        must(p, "task", "done", "1")
        assert must(p, "task")["result"]["tasks"][0]["done"] is True
    elif action in ("task-move", "task-stage"):  # (moved or not, staged or not: never lost or doubled)
        tasks = must(p, "task")["result"]["tasks"]
        assert sorted(t["text"] for t in tasks) == ["one", "three", "two"], tasks
        assert [t["text"] for t in tasks] in (["one", "two", "three"], ["three", "one", "two"]), tasks
        assert {t.get("stage") for t in tasks} <= {None, "Mixing"}
        must(p, *ACTIONS[action])
    elif action == "notion-task":  # (the task once or not at all; the queue whole; queued by the next sync if lost)
        from dawcommit.notion import sync
        from dawcommit.project import Repo

        texts = [t["text"] for t in must(p, "task")["result"]["tasks"]]
        assert texts in ([], ["new bridge"]), texts
        q = project.notion_queue(p)
        assert len([x for x in q if x["op"] == "task.create"]) <= len(texts), q
        r = Repo.open(p)
        sync.queue(r, "comment", version="", title="after")  # (the queue can be added to)
        must(p, "task", "add", "vocals")
        assert len(project.notion_queue(p)) >= 2
    elif action.startswith("rename-"):  # (the songs first, then the list: renaming again finishes it)
        project.renamed_or_not(p, action)
    elif action == "summaries":  # (only a cache: a broken one is made again)
        must(p, "summaries")
        assert must(p, "summaries")["result"]["summarized"] == 0
    check_sound(p)


@pytest.mark.parametrize("kind", ["crash", "power"])
@pytest.mark.parametrize("action", list(ACTIONS))
def test_stopped_part_way_loses_nothing(template, tmp_path, action, kind):
    first = _prepare(template, str(tmp_path / "count"), action)
    n = steps(lambda: must(first, *ACTIONS[action]))
    # (summaries takes no lock: writing its cache, flushing and renaming are all its steps)
    assert n >= 3 if action == "summaries" else n > 3, n
    for i in points(n, MOST):
        p = _prepare(template, str(tmp_path / f"{i}"), action)
        f = Faults(i, kind)
        with f.active():
            try:
                dcm(p, *ACTIONS[action])
            except Crash:
                pass
        assert f.hit, (i, n)
        try:
            _after(p, action)
        except AssertionError as e:
            raise AssertionError(f"{action}: stopped ({kind}) at step {i} of {n}: {e}") from None


def test_a_real_crash(template, tmp_path):
    """The same with the process killed for real (os._exit, no clean-up),
    at a few steps of a switch."""
    first = project.copy(template, str(tmp_path / "count"))
    n = steps(lambda: must(first, "switch", "idea"))
    for i in points(n, 5):
        p = project.copy(template, str(tmp_path / f"{i}"))
        code = subprocess.run([sys.executable, "-c", _CHILD, p, str(i)], cwd=os.path.dirname(os.path.dirname(
            os.path.dirname(os.path.abspath(__file__))))).returncode
        assert code == 137, code
        _after(p, "switch")


_CHILD = """
import os, sys
sys.path.insert(0, os.getcwd())
from tests.stress.faults import Crash, Faults
from tests.stress.project import dcm
from dawcommit.platform import livecheck
livecheck.live_pids = lambda: []  # (as tests/conftest.py: never the computer's own Live)
p, at = sys.argv[1], int(sys.argv[2])
f = Faults(at)
with f.active():
    try:
        dcm(p, "switch", "idea")
    except Crash:
        os._exit(137)
os._exit(0)
"""
