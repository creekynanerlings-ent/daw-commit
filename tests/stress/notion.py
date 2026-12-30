"""A song linked to the fake Notion, and the checks that DAW Commit and
Notion agree, with nothing lost and nothing twice."""

from __future__ import annotations

from collections import Counter

from ..unit.notion.fake import Fake, music_projects
from .project import dcm, must


def linked(fake: Fake, root: str) -> dict:
    """A song in the fake's Music Projects, linked to the project at root,
    with two tasks there and two here, all synced."""
    s = fake.store
    songs, tasks = music_projects(s)
    page = s.add_row(songs, {"Name": "SONG", "Status": "Session"})
    s.add_row(tasks, {"Name": "From Notion", "Status": "In progress", "Music Project": [page]})
    s.add_row(tasks, {"Name": "Done in Notion", "Status": "Done", "Music Project": [page]})
    must(root, "task", "add", "Record the bridge")
    must(root, "task", "add", "Tame the kick")
    must(root, "notion", "link", page)
    return {"page": page, "songs": songs, "tasks": tasks}


def rows(fake: Fake, song: dict) -> list[dict]:
    """This song's tasks in Notion."""
    return [p for _, p in fake.store.rows(song["tasks"]) if song["page"] in (p.get("Music Project") or [])]


def tasks(root: str) -> list[dict]:
    """The song's tasks as kept (with their Notion page ids)."""
    from dawcommit.project import Repo

    return Repo.open(root).tasks()


def agree(fake: Fake, root: str, song: dict, removed: set[str] = frozenset()) -> None:
    """After a sync that went through: every task here is in Notion once, with
    the same name and whether it's done; every task there is here once
    (but those removed here, which stay in Notion); no doubles either side."""
    here = tasks(root)
    there = rows(fake, song)
    names_here = Counter(t["text"] for t in here)
    names_there = Counter(p["Name"] for p in there)
    assert all(n == 1 for n in names_here.values()), ("twice here", names_here)
    assert all(n == 1 for n in names_there.values()), ("twice in Notion", names_there)
    assert set(names_there) - set(names_here) <= set(removed), (set(names_there), set(names_here))
    assert set(names_here) <= set(names_there), ("not in Notion", set(names_here) - set(names_there))
    by = {p["Name"]: p for p in there}
    for t in here:
        assert (by[t["text"]]["Status"] == "Done") == t["done"], (t, by[t["text"]])
    ids = {i for i, p in fake.store.rows(song["tasks"])}
    assert all(t.get("notion") in ids for t in here), "a task points at a page Notion doesn't have"


def sync(root: str) -> tuple[int, dict]:
    return dcm(root, "notion", "sync")
