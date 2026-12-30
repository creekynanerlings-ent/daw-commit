"""The song's tasks (project/tasks.py): one list, the same on every branch
and version; old per-version to-dos moved in once."""

from __future__ import annotations

import json
import os

import pytest

from dawcommit.project import R3VError, TasksError

from ...conftest import write


@pytest.fixture
def two(repo):
    """A repo with two versions: (older, newer)."""
    write(repo.root, "a.txt", "one")
    a = repo.snapshot("one")
    write(repo.root, "a.txt", "two")
    b = repo.snapshot("two")
    return a.id, b.id


def test_add_done_undo_edit_remove(repo, two):
    _, b = two
    _, t = repo.task("add", "  new   bridge ")
    assert t["text"] == "new bridge" and t["done"] is False and t["added_in"] == b and t["id"].startswith("t-")
    repo.task("add", "check the low end")
    tasks, t = repo.task("done", "1")
    assert t["done"] is True and t["done_in"] == b and t["done_at"]
    _, t = repo.task("undo", t["id"])  # (by id too)
    assert t["done"] is False and "done_in" not in t and "done_at" not in t
    _, t = repo.task("edit", "2 check the low end on headphones")
    assert t["text"] == "check the low end on headphones"
    tasks, gone = repo.task("remove", "1")
    assert gone is None and [x["text"] for x in tasks] == ["check the low end on headphones"]
    for op, arg in (("done", "3"), ("done", "x"), ("add", "  "), ("edit", "1 "), ("explode", "1")):
        with pytest.raises(R3VError):
            repo.task(op, arg)


def test_the_same_on_every_branch_and_version(repo, two):
    a, _ = two
    repo.task("add", "new bridge")
    repo.create_branch("idea")  # (and switches to it)
    assert [t["text"] for t in repo.tasks()] == ["new bridge"]
    repo.task("done", "1")
    repo.switch_branch("main")
    repo.goto(a, discard=False)
    assert repo.tasks()[0]["done"] is True and repo.open_tasks() == 0


def test_tasks_change_no_version(repo, two):
    before = [m.id for m in repo.log()]
    repo.task("add", "new bridge")
    repo.task("done", "1")
    assert [m.id for m in repo.log()] == before and repo.status() == []


def test_old_todos_move_in_once(repo, two):
    a, b = two
    labels = {"format": 1, "versions": {
        a: {"todos": [{"text": "new bridge", "done": False}, {"text": "mix vocals", "done": False}]},
        b: {"note": "kick", "todos": [{"text": "New  bridge", "done": True}, {"text": "", "done": False}]}}}
    path = os.path.join(repo.dir, "labels.json")
    with open(path, "w") as f:
        json.dump(labels, f)
    first = repo.tasks()
    # oldest version first; the same text once, done since it was done in b
    assert [(t["text"], t["done"], t.get("done_in")) for t in first] == [("new bridge", True, b), ("mix vocals", False, None)]
    assert repo.tasks() == first  # (same ids every time, before anything is written)
    assert not os.path.exists(os.path.join(repo.dir, "tasks.json"))
    repo.task("done", "2")  # the first change writes them
    assert os.path.exists(os.path.join(repo.dir, "tasks.json"))
    assert [t["id"] for t in repo.tasks()] == [t["id"] for t in first]
    with open(path) as f:
        assert json.load(f) == labels  # (left as it was)
    repo.task("remove", "1")
    assert [t["text"] for t in repo.tasks()] == ["mix vocals"]  # (not moved in again)


def test_a_broken_file_is_kept(repo, two):
    path = os.path.join(repo.dir, "tasks.json")
    with open(path, "w") as f:
        f.write("{not json")
    with pytest.raises(TasksError):
        repo.tasks()
    with pytest.raises(TasksError):
        repo.task("add", "new bridge")
    assert open(path).read() == "{not json" and repo.open_tasks() == 0


def test_move_puts_a_task_in_its_place(repo, two):
    for t in ("one", "two", "three"):
        repo.task("add", t)
    tasks, t = repo.task("move", "3 1")
    assert t["text"] == "three" and [x["text"] for x in tasks] == ["three", "one", "two"]
    tasks, _ = repo.task("move", f"{tasks[0]['id']} 99")  # (by id; past the end: the end)
    assert [x["text"] for x in tasks] == ["one", "two", "three"]
    assert [x["text"] for x in repo.tasks()] == ["one", "two", "three"]  # (kept)
    with pytest.raises(R3VError):
        repo.task("move", "1 top")


def test_a_stage_is_kept_cleaned_and_cleared(repo, two):
    _, t = repo.task("add", "comp the vocals", {"stage": "recording"})
    assert t["stage"] == "Recording"  # (one of the stages: its own case)
    _, t = repo.task("stage", "1 Sound design")  # (another name, as Notion's may be)
    assert t["stage"] == "Sound design"
    _, t = repo.task("stage", "1 none")
    assert "stage" not in t
    _, t = repo.task("add", "no stage", {"stage": ""})
    assert "stage" not in t
    with pytest.raises(R3VError):
        repo.task("stage", "1 " + "x" * 41)


def test_old_task_files_without_order_or_stages_load(repo, two):
    path = os.path.join(repo.dir, "tasks.json")
    with open(path, "w") as f:
        json.dump({"format": 1, "tasks": [{"id": "t-1", "text": "old", "done": False, "added": "x"}],
                   "moved_todos": True}, f)
    tasks, t = repo.task("stage", "1 Mixing")
    assert t["stage"] == "Mixing" and tasks[0]["text"] == "old"
