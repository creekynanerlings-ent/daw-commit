"""Notion going wrong in the middle of a sync: every call of a sync fails in
turn, in every way it can (an error, busy, the answer lost after Notion did
the work, a garbled answer, the connection dropped). After that, the song
still loads, nothing is lost, and the next sync makes both sides agree with
nothing sent twice."""

from __future__ import annotations

import os

import pytest

from dawcommit.platform import livecheck

from .notion import agree, linked, rows, sync, tasks
from .project import must

MODES = ["500", "rate", "lost", "garbled", "drop"]


def _changes(root: str) -> None:
    """What a musician does between two syncs: new tasks, one ticked off, one
    renamed, a version saved (a comment on the song's page)."""
    must(root, "task", "add", "Bounce stems")
    must(root, "task", "add", "Send to Dana")
    must(root, "task", "done", "1")
    must(root, "task", "edit", "2", "Tame the kick at 60 Hz")
    must(root, "commit", "-m", "drop finally hits")


@pytest.fixture
def setup(connected, new_project, monkeypatch):
    monkeypatch.setenv("R3V_AUTHOR", "sam")
    monkeypatch.setattr(livecheck, "open_set", lambda root: "")

    def make():
        connected.store.__init__()  # (an empty workspace: where Music Projects was is forgotten too)
        place = os.path.join(os.environ["DCM_CONFIG_DIR"], "notion-template.json")
        if os.path.exists(place):
            os.remove(place)
        root = new_project(f"Song {len(made)} Project")
        made.append(root)
        must(root, "init")
        song = linked(connected, root)
        _changes(root)
        return root, song

    made: list[str] = []
    return make


def _calls_in_a_sync(connected, setup) -> int:
    root, song = setup()
    before = len(connected.calls)
    code, r = sync(root)
    assert code == 0 and not r["result"].get("error"), r
    agree(connected, root, song)
    return len(connected.calls) - before


def test_every_call_failing_every_way_loses_nothing_and_sends_nothing_twice(connected, setup):
    n = _calls_in_a_sync(connected, setup)
    assert n >= 5, n
    for k in range(n):
        for mode in MODES:
            root, song = setup()
            comments = len(connected.store.comments)
            connected.fail["*"] = [None] * k + [mode]
            code, r = sync(root)
            connected.fail.clear()
            assert code in (0, 1), (k, mode, r)
            err = r.get("result", {}).get("error") or r.get("error") or {}
            if err:  # (said in plain words: no Python, no raw HTTP)
                assert "Traceback" not in err["message"] and "<html" not in err["message"], (k, mode, err)
            tasks(root)  # (the song still loads)
            for _ in range(2):  # (one more sync puts it right; another changes nothing)
                code, r = sync(root)
                assert code == 0 and not r["result"].get("error"), (k, mode, r)
            agree(connected, root, song)
            notes = [c for c in connected.store.comments[comments:] if "drop finally hits" in c[1]]
            assert len(notes) <= 1, (k, mode, "the version's comment twice", notes)
            assert len(rows(connected, song)) == 6, (k, mode, [p["Name"] for p in rows(connected, song)])


def test_a_short_wait_is_waited_out_and_a_long_one_keeps_the_changes(connected, setup):
    root, song = setup()
    connected.fail["*"] = [None, "rate", None, "rate"]  # (Notion: slow down, for a moment)
    code, r = sync(root)
    assert code == 0 and not r["result"].get("error"), r
    agree(connected, root, song)

    root, song = setup()
    connected.fail["*"] = [None, "usage"]  # (the workspace's allowance used up: about 55 minutes)
    code, r = sync(root)
    connected.fail.clear()
    err = r["result"]["error"]
    assert err["code"] == "notion_rate_limited" and "min" in err["message"], err
    from dawcommit.notion import sync as nsync
    from dawcommit.project import Repo

    assert nsync.queue_of(Repo.open(root)), "the changes were dropped"
    code, r = sync(root)
    assert code == 0 and not r["result"].get("error"), r
    agree(connected, root, song)


def test_the_key_running_out_mid_sync_is_renewed_once(connected, setup):
    root, song = setup()
    renewals = len(connected.used_refresh)
    connected.fail["*"] = [None, None, "expire"]
    code, r = sync(root)
    assert code == 0 and not r["result"].get("error"), r
    assert len(connected.used_refresh) == renewals + 1
    agree(connected, root, song)


def test_signed_out_mid_sync_loses_nothing_and_goes_on_after_connecting_again(connected, setup):
    from dawcommit.notion import oauth

    from ..unit.notion.conftest import allow

    root, song = setup()
    connected.fail["*"] = [None, None, "signout"]
    code, r = sync(root)
    err = r["result"].get("error") or r.get("error")
    assert err and err["code"] == "notion_signed_out" and "connect again" in err["message"], r
    assert len(tasks(root)) == 6  # (nothing lost here)
    url, pending = oauth.start("http://127.0.0.1:9/notion/callback")
    oauth.finish(pending, allow(url))
    code, r = sync(root)
    assert code == 0 and not r["result"].get("error"), r
    agree(connected, root, song)
