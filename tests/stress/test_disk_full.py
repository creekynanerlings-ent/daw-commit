"""The disk filling up part-way through saving, backing up, switching or
discarding (every write from some point on fails with "no space left")
loses nothing and leaves no half-written files behind: the action fails
with a message, the project still checks out, and once there's room again
the same action works."""

from __future__ import annotations

import os

import pytest

from . import project
from .faults import Faults, points, steps
from .project import check_sound, dcm, must

ACTIONS = {
    "save": ["commit", "-m", "Notes"],
    "backup": ["backup", "idea", "--collect"],
    "switch": ["switch", "idea"],
    "discard": ["discard"],
    "tag": ["tag", "HEAD", "Master"],
    "star": ["star", "HEAD"],
    "restore": ["restore", "HEAD", "notes.txt"],
    "task": ["task", "add", "new bridge"],
    "notion-task": ["task", "add", "new bridge"],  # (the song linked to Notion: the task is queued to go too)
}

MOST = 30


@pytest.fixture(scope="module")
def template(tmp_path_factory):
    if not project.LIVE.exists():
        pytest.skip("upstream/r3v submodule not checked out")
    return project.make(str(tmp_path_factory.mktemp("template")))


def _leftovers(root: str) -> list[str]:
    """Temporary files a write left (write_atomic's .r3v-*, the store's
    put-* and blob-*)."""
    found = []
    for folder, _, files in os.walk(root):
        rel = os.path.relpath(folder, root)
        for f in files:
            if f.startswith(".r3v-") or (os.path.basename(folder) == "tmp" and f.startswith(("put-", "blob-"))):
                found.append(os.path.join(rel, f))
    return found


@pytest.mark.parametrize("action", list(ACTIONS))
def test_disk_full_part_way(template, tmp_path, action):
    first = project.copy(template, str(tmp_path / "count"))
    n = steps(lambda: must(first, *ACTIONS[action]), "full")
    assert n >= 1, n
    for i in points(n, MOST):
        root = str(tmp_path / f"{i}")
        p = project.copy(template, root)
        if action == "notion-task":
            project.link_notion(p)
        f = Faults(i, "full")
        with f.active():
            code, r = dcm(p, *ACTIONS[action])
        where = f"{action}: disk full from write {i} of {n}"
        assert f.hit, where
        if action == "notion-task" and code == 0:  # (the task was saved; queuing it for Notion never stops that)
            assert [t["text"] for t in must(p, "task")["result"]["tasks"]] == ["new bridge"], where
            project.notion_queue(p)
            assert _leftovers(root) == [], (where, _leftovers(root))
            check_sound(p)
            continue
        assert code != 0, (where, r)  # it says it failed...
        assert "No space left" in r["error"]["message"] or r["error"]["code"] in ("disk_full", "not_enough_space"), \
            (where, r)  # ...and why
        assert _leftovers(root) == [], (where, _leftovers(root))
        try:
            check_sound(p)
            project.unsaved_kept(p) if action != "switch" else None
            # With room again, the same action works.
            if action == "discard" and project.read(p, "notes.txt") != project.UNSAVED:
                continue  # (it got as far as discarding: nothing left to discard)
            if action == "switch" and check_sound(p).get("branch") == "idea":
                continue  # (the switch had finished)
            must(p, *ACTIONS[action])
            check_sound(p)
            if action == "switch":
                must(p, "switch", "main")
                assert project.read(p, "notes.txt") == project.UNSAVED, where
        except AssertionError as e:
            raise AssertionError(f"{where}: {e}") from None


def test_disk_full_while_summarizing_is_no_failure(template, tmp_path):
    """summaries.json is only a cache: with the disk full, working summaries
    out still answers, leaves nothing half-written, and keeps them next time."""
    first = project.copy(template, str(tmp_path / "count"))
    n = steps(lambda: must(first, "summaries"), "full")
    assert n >= 1, n
    for i in points(n, MOST):
        root = str(tmp_path / f"{i}")
        p = project.copy(template, root)
        f = Faults(i, "full")
        with f.active():
            code, r = dcm(p, "summaries")
        assert f.hit and code == 0, (i, r)
        assert _leftovers(root) == [], (i, _leftovers(root))
        check_sound(p)
        must(p, "summaries")
        assert must(p, "summaries")["result"]["summarized"] == 0
