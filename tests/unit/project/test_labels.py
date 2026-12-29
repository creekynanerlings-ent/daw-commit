"""Milestone tags, notes and to-dos (project/labels.py)."""

from __future__ import annotations

import os

import pytest

from dawcommit.project import LabelsError, R3VError
from dawcommit.project.verify import verify

from ...conftest import write


@pytest.fixture
def two(repo):
    """A repo with two versions: (older, newer)."""
    write(repo.root, "a.txt", "one")
    a = repo.snapshot("one")
    write(repo.root, "a.txt", "two")
    b = repo.snapshot("two")
    return a.id, b.id


def test_tags_round_trip_and_change_no_id(repo, two):
    a, b = two
    before = [m.id for m in repo.log()]
    repo.tag(a, "Demo")
    repo.tag(b, "  Mix   v3 ")
    repo.tag(b, "Master")
    assert repo.labels_of(b)["tags"] == ["Mix v3", "Master"]
    assert [m.id for m in repo.log()] == before  # (labels aren't in the records)
    assert repo.tags() == {"Mix v3": [b], "Master": [b], "Demo": [a]}
    id, lab = repo.tag(b, "master", remove=True)
    assert id == b and lab["tags"] == ["Mix v3"]
    with pytest.raises(R3VError, match="no tag"):
        repo.tag(b, "Master", remove=True)


def test_a_tag_on_several_versions_names_the_newest(repo, two):
    a, b = two
    repo.tag(a, "Mix")
    assert repo.resolve("mix") == a
    repo.tag(b, "Mix")
    assert repo.tagged("MIX") == [b, a]
    assert repo.resolve("Mix") == b
    assert repo.resolve(a[:8]) == a  # (an id's start still wins)
    with pytest.raises(R3VError, match="unknown snapshot"):
        repo.resolve("Released")


def test_tag_names_are_checked(repo, two):
    for bad in ("", "   ", "HEAD", "head~2", "x" * 41):
        with pytest.raises(R3VError):
            repo.tag(two[1], bad)


def test_notes_and_todos(repo, two):
    _, b = two
    repo.set_note(b, "kick too loud\n")
    repo.todo(b, "add", "new bridge")
    repo.todo(b, "add", "check the low end")
    repo.todo(b, "done", "1")
    _, lab = repo.todo(b, "remove", "2")
    assert lab == {"note": "kick too loud", "todos": [{"text": "new bridge", "done": True}]}
    _, lab = repo.todo(b, "undone", "1")
    assert lab["todos"][0]["done"] is False
    for op, arg in (("done", "3"), ("done", "x"), ("add", "  ")):
        with pytest.raises(R3VError):
            repo.todo(b, op, arg)
    _, lab = repo.set_note(b, "")
    assert "note" not in lab


def test_emptied_labels_leave_no_trace(repo, two):
    _, b = two
    repo.tag(b, "Demo")
    repo.tag(b, "Demo", remove=True)
    assert repo.labels() == {}


def test_a_broken_file_is_reported_not_fatal(repo, two):
    _, b = two
    repo.tag(b, "Demo")
    path = os.path.join(repo.dir, "labels.json")
    with open(path, "w") as f:
        f.write("{not json")
    with pytest.raises(LabelsError):
        repo.labels()
    assert repo.labels_of(b) == {}  # history still shows
    with pytest.raises(LabelsError):
        repo.tag(b, "Mix")  # and nothing is written over it
    with open(path) as f:
        assert f.read() == "{not json"
    res = verify(repo)
    assert res["open_problems"] == 1 and res["problems"][0]["kind"] == "labels"
