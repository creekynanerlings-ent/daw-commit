"""Stopping the engine part-way through what it does with Notion (a crash,
a power cut, or the disk filling up), at every step of its disk work or a
spread of them: a sync, linking a song, a milestone moving the card, a new
stage, and disconnecting. After that the song opens, its tasks, Notion queue
and link are whole, and the next sync makes both sides agree with nothing
twice (as test_crash.py and test_disk_full.py do for the rest)."""

from __future__ import annotations

import os

import pytest

from dawcommit.platform import livecheck

from ..unit.notion.conftest import allow
from .faults import Crash, Faults, points, steps
from .notion import agree, linked, sync
from .project import check_sound, dcm, must

ACTIONS = ["sync", "link", "milestone", "new-stage", "disconnect"]
MOST = 12


def _prepare(fake, root: str, action: str) -> dict:
    """The song, ready for the action; what the action runs."""
    fake.store.__init__()
    for f in ("notion-template.json", "settings.json"):  # (where Music Projects was, and the lists)
        if os.path.exists(os.path.join(os.environ["DCM_CONFIG_DIR"], f)):
            os.remove(os.path.join(os.environ["DCM_CONFIG_DIR"], f))

    if not _key_works(fake):
        _connect()
    must(root, "init")
    song = linked(fake, root)
    must(root, "task", "add", "Bounce stems")
    must(root, "task", "done", "1")
    must(root, "commit", "-m", "drop finally hits")
    song["run"] = ["notion", "sync"]
    if action == "link":  # (linked again, after unlinking: the tasks are found, not made again)
        must(root, "notion", "unlink")
        must(root, "task", "add", "Send to Dana")
        song["run"] = ["notion", "link", song["page"]]
    elif action == "milestone":
        must(root, "notion", "set", "--milestones", "on")
        must(root, "tag", "HEAD", "Master")
    elif action == "new-stage":
        must(root, "stages", "add", "Sound design")
        must(root, "task", "--stage", "Sound design", "add", "Design the riser")
    elif action == "disconnect":
        song["run"] = ["notion", "disconnect"]
    return song


def _key_works(fake) -> bool:
    """The kept key is one Notion still takes (a disconnect stopped part-way
    may have taken it back from Notion and not yet forgotten it here)."""
    from dawcommit.notion import keys

    conn = keys.load()
    return bool(conn) and conn.get("refresh_token") not in fake.revoked


def _connect() -> None:
    from dawcommit.notion import oauth

    url, pending = oauth.start("http://127.0.0.1:9/notion/callback")
    oauth.finish(pending, allow(url))


def _after(fake, root: str, song: dict, where: str) -> None:
    from dawcommit.notion import keys
    from dawcommit.notion import sync as nsync
    from dawcommit.project import Repo

    try:
        check_sound(root)
        r = Repo.open(root)
        r.tasks()
        nsync.queue_of(r)
        if keys.load() is None:  # (disconnected: connect again)
            _connect()
        elif not _key_works(fake):  # (disconnecting stopped after Notion took the key back: it says so, then connect again)
            code, res = sync(root)
            assert res["result"].get("error", {}).get("code") == "notion_signed_out", res
            _connect()
        if not nsync.link_of(Repo.open(root)):  # (linking stopped before it was kept: link again)
            must(root, "notion", "link", song["page"])
        for _ in range(2):
            code, res = sync(root)
            assert code == 0 and not res["result"].get("error"), res
        agree(fake, root, song)
        notes = [c for c in fake.store.comments if "drop finally hits" in c[1]]
        assert len(notes) <= 1, ("the version's comment twice", notes)
        check_sound(root)
    except AssertionError as e:
        raise AssertionError(f"{where}: {e}") from None


@pytest.fixture
def env(connected, monkeypatch):
    monkeypatch.setenv("R3V_AUTHOR", "sam")
    monkeypatch.setattr(livecheck, "open_set", lambda root: "")
    return connected


@pytest.mark.parametrize("kind", ["crash", "power", "full"])
@pytest.mark.parametrize("action", ACTIONS)
def test_notion_stopped_part_way_loses_nothing_and_makes_nothing_twice(env, new_project, action, kind):
    first = new_project("Count Project")
    song = _prepare(env, first, action)
    n = steps(lambda: dcm(first, *song["run"]), kind)
    if n == 0:
        pytest.skip(f"{action} writes nothing to disk")
    for i in points(n, MOST):
        root = new_project(f"At {i} Project")
        song = _prepare(env, root, action)
        f = Faults(i, kind)
        with f.active():
            try:
                code, r = dcm(root, *song["run"])
                if kind == "full" and code != 0:
                    assert "Traceback" not in r["error"]["message"], r
            except Crash:
                pass
        assert f.hit, (action, kind, i, n)
        _after(env, root, song, f"{action}: stopped ({kind}) at step {i} of {n}")


def test_linking_the_same_page_again_makes_nothing_twice(env, new_project):
    root = new_project()
    song = _prepare(env, root, "link")
    must(root, *song["run"])
    _after(env, root, song, "linked again")
