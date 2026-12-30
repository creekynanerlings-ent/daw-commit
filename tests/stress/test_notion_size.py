"""A big song and a big Notion: a sync's time and memory, how often it reads
a page of rows, a week's changes sent at once, and saving a version not held
up by Notion being away. Slow: run only before a release (pytest -m release)."""

from __future__ import annotations

import os
import time
import tracemalloc

import pytest

from dawcommit.platform import livecheck

from .notion import agree, linked, rows, sync, tasks
from .project import must

pytestmark = pytest.mark.release


@pytest.fixture
def env(connected, monkeypatch):
    monkeypatch.setenv("R3V_AUTHOR", "sam")
    monkeypatch.setattr(livecheck, "open_set", lambda root: "")
    return connected


def _many_here(root: str, n: int) -> None:
    """n new tasks here at once (as if added over months), each queued for Notion."""
    from dawcommit.notion import sync as nsync
    from dawcommit.project import Repo

    r = Repo.open(root)
    ts = r.tasks()
    for i in range(n):
        ts.append({"id": r.new_task_id(ts), "text": f"Idea {i}", "done": i % 3 == 0, "added": "2026-12-01T10:00:00Z"})
    r.save_tasks(ts)
    q = nsync.queue_of(r)
    have = {t.get("notion") for t in ts}
    for t in ts:
        if not t.get("notion") and t["id"] not in have:
            q.append(nsync._item("task.create", task=t["id"]))
    nsync._save_queue(r, q)


def test_a_big_song_in_a_big_notion_syncs_in_time_reading_each_page_once(env, new_project):
    root = new_project()
    must(root, "init")
    song = linked(env, root)
    s = env.store
    for i in range(3500):  # (other songs' tasks in the same database)
        s.add_row(song["tasks"], {"Name": f"Other {i}", "Status": "Not started", "Music Project": []})
    for i in range(1500):  # (this song's, made in Notion)
        s.add_row(song["tasks"], {"Name": f"Notion {i}", "Status": "Done" if i % 2 else "In progress",
                                  "Music Project": [song["page"]]})
    code, r = sync(root)
    assert code == 0 and not r["result"].get("error"), r
    _many_here(root, 500)
    pages = -(-len(s.rows(song["tasks"])) // 100) + 5  # (each page of rows once, after the 500 are made)
    before = env.calls.count("notion-query-data-sources")
    tracemalloc.start()
    t0 = time.perf_counter()
    code, r = sync(root)
    took = time.perf_counter() - t0
    peak = tracemalloc.get_traced_memory()[1]
    tracemalloc.stop()
    assert code == 0 and not r["result"].get("error"), r
    assert took < 60, took
    assert peak < 300 * 1024 * 1024, peak
    assert env.calls.count("notion-query-data-sources") - before <= pages
    agree(env, root, song)
    assert len(tasks(root)) == 2004 and len(rows(env, song)) == 2004


def test_a_weeks_changes_go_in_one_sync(env, new_project):
    root = new_project()
    must(root, "init")
    song = linked(env, root)
    os.environ["DCM_NOTION_MCP"], url = "http://127.0.0.1:9", os.environ["DCM_NOTION_MCP"]  # (offline)
    try:
        _many_here(root, 300)
        for n in range(1, 201):
            must(root, "task", "done" if n % 2 else "undo", str(n))
        code, r = sync(root)
        assert r["result"]["error"]["code"] == "notion_offline", r
    finally:
        os.environ["DCM_NOTION_MCP"] = url
    from dawcommit.notion import sync as nsync
    from dawcommit.project import Repo

    assert len(nsync.queue_of(Repo.open(root))) >= 300
    code, r = sync(root)
    assert code == 0 and not r["result"].get("error"), r
    assert nsync.queue_of(Repo.open(root)) == []
    agree(env, root, song)


def test_saving_with_notion_away_is_no_slower(env, new_project, monkeypatch):
    def took(root: str) -> float:
        best = 1e9
        for i in range(3):
            with open(os.path.join(root, "notes.txt"), "a") as f:
                f.write(f"take {i}\n")
            t0 = time.perf_counter()
            must(root, "commit", "-m", f"take {i}")
            best = min(best, time.perf_counter() - t0)
        return best

    plain = new_project("Plain Project")
    must(plain, "init")
    alone = took(plain)
    root = new_project("Linked Project")
    must(root, "init")
    linked(env, root)
    monkeypatch.setenv("DCM_NOTION_MCP", "http://127.0.0.1:9")  # (Notion away)
    monkeypatch.setenv("DCM_NOTION_SPAWN", "1")  # (the background sync after a save, as for real)
    away = took(root)
    assert away < alone * 1.5 + 0.25, (away, alone)
