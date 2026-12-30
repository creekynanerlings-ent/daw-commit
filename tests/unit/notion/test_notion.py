"""Notion (optional): signing in through Notion's MCP service, the Music
Projects template, linking a song, and keeping tasks, versions and
milestones in step, against a fake Notion (fake.py)."""

from __future__ import annotations

import json
import os
import time

import pytest

from dawcommit.notion import NotionError, keys, oauth, template
from dawcommit.notion.backend import connect
from dawcommit.platform import livecheck

from ...conftest import write
from ..cli.test_cli import js
from .conftest import allow
from .fake import music_projects

# --- signing in ---


def test_connect_with_no_secret_and_pkce(fake, kr):
    url, pending = oauth.start("http://127.0.0.1:9/notion/callback")
    assert "code_challenge=" in url and "client_secret" not in json.dumps(pending)
    conn = oauth.finish(pending, allow(url))
    assert conn["kind"] == "mcp" and conn["access_token"] in fake.access and conn["refresh_token"]
    assert keys.load() == conn  # (in its private file)
    assert conn["expires_at"] > time.time() + 8 * 3600 - 60


def test_a_wrong_or_late_one_time_value_is_refused(fake):
    url, pending = oauth.start("http://127.0.0.1:9/notion/callback")
    back = allow(url)
    with pytest.raises(NotionError, match="didn't come from"):
        oauth.finish(pending, {**back, "state": "someone-else"})
    with pytest.raises(NotionError, match="isn't current"):
        oauth.finish(None, back)
    with pytest.raises(NotionError, match="Cancel"):
        oauth.finish(pending, {"error": "access_denied", "state": pending["state"]})
    pending["started"] -= oauth.PENDING_SECONDS + 1
    with pytest.raises(NotionError, match="isn't current"):
        oauth.finish(pending, back)
    assert keys.load() is None


def test_keys_renew_once_and_a_reused_renewal_signs_out(connected):
    fake = connected
    conn = keys.load()
    conn["expires_at"] = int(time.time())  # (about to run out)
    keys.save(conn)
    new = oauth.fresh()
    assert new["access_token"] != conn["access_token"] and new["access_token"] in fake.access
    assert oauth.fresh()["access_token"] == new["access_token"]  # (good for a while: not renewed again)
    keys.save({**new, "refresh_token": conn["refresh_token"], "expires_at": 0})  # (an old renewal key)
    with pytest.raises(NotionError) as e:
        oauth.fresh()
    assert e.value.kind == "signed_out"


def test_a_key_notion_refuses_is_renewed_and_the_call_made_again(connected):
    connected.expire_next = True
    assert connect().workspace() == "Sam's Studio"


def test_keys_are_never_written_but_to_their_own_file(connected, tmp_path):
    conn = keys.load()
    for folder in (os.environ["DCM_CONFIG_DIR"], str(tmp_path)):
        for dp, _, fs in os.walk(folder):
            for f in fs:
                if os.path.join(dp, f) == keys.path():
                    continue
                data = open(os.path.join(dp, f), "rb").read()
                assert conn["access_token"].encode() not in data and conn["refresh_token"].encode() not in data


def test_disconnect_revokes_and_forgets(connected):
    from dawcommit.cli.notioncmd import disconnect

    conn = keys.load()
    disconnect()
    assert keys.load() is None and conn["refresh_token"] in connected.revoked


# --- the template ---


def test_music_projects_is_made_when_missing_with_its_columns(connected):
    b = connect()
    p = template.profile()
    assert template.find(b, p, "w") is None
    got = template.create(b, "w")
    s = connected.store
    songs, tasks = s.sources[got["songs"]], s.sources[got["tasks"]]
    assert songs["title"] == "Music Projects & Releases" and tasks["title"] == "Studio Tasks"
    status = [o["name"] for g in songs["props"]["Status"]["groups"].values() for o in g]
    assert status == ["Idea", "In progress", "Session", "Arrangement", "Recording/Editing", "Mixing", "Mastering",
                      "Released"]
    assert songs["props"]["Status"]["groups"]["complete"] == [{"name": "Mastering", "color": "gray"},
                                                              {"name": "Released", "color": "gray"}]
    assert tasks["props"]["Music Project"] == {"type": "relation", "to": got["songs"], "dual": "Studio Tasks"}
    assert set(tasks["props"]) == {"Name", "Assigned To", "Due Date", "Music Project", "Status", "Task Type"}
    assert songs["props"]["Relation"] == {"type": "relation", "to": got["songs"], "dual": ""}  # (a song's album)
    assert [o["name"] for o in songs["props"]["Genre"]["options"]] == ["Hip-Hop", "Lo-Fi", "Trap", "Chill R&B"]
    assert "'Hip-Hop':purple" in connected.ddl["Music Projects & Releases"]  # (the colours as docs/notion-template.md)
    assert "'Song':brown" in connected.ddl["Music Projects & Releases"]
    assert "'Recording':orange" in connected.ddl["Studio Tasks"] and "'Stem':pink" in connected.ddl["Assets & Tools"]
    views = {d["title"]: d.get("views") for d in s.sources.values()}
    assert views["Music Projects & Releases"][1]["type"] == "board"  # (after Notion's own Default view)
    assert 'GROUP BY "Status"' in views["Music Projects & Releases"][1]["configure"]
    assert views["Studio Tasks"][1]["type"] == "list" and views["Assets & Tools"][1]["type"] == "gallery"
    assert len(s.sources) == 3 and [(p["props"], p["icon"]) for p in s.pages.values()] == [
        ({"title": "Music Projects"}, "icons/music_red")]
    assert template.find(b, p, "w")["songs"] == got["songs"]  # (found again: nothing made twice)


def test_making_it_carries_on_after_stopping_half_way(connected):
    b = connect()
    connected.fail["notion-create-database"] = [500]
    with pytest.raises(NotionError):
        template.create(b, "w")
    connected.fail.clear()
    connected.fail["notion-create-view"] = [500]
    with pytest.raises(NotionError):
        template.create(b, "w")
    connected.fail.clear()
    got = template.create(b, "w")
    s = connected.store
    assert [len(d.get("views", [])) for d in s.sources.values()] == [2, 2, 2]
    assert list(s.sources[got["songs"]]["props"]).count("Relation") == 1
    assert len([p for p in s.pages.values() if p["ds"] is None]) == 1  # (one Music Projects page)
    assert sorted(d["title"] for d in s.sources.values()) == ["Assets & Tools", "Music Projects & Releases",
                                                               "Studio Tasks"]
    assert got["tasks"]


def test_an_existing_template_is_used_and_a_mismatch_said(connected):
    b = connect()
    songs, tasks = music_projects(connected.store)
    got = template.find(b, template.profile(), "w")
    assert got == {"songs": songs, "tasks": tasks, "problems": []}
    connected.store.sources[tasks]["props"].pop("Music Project")
    template.forget()
    got = template.find(b, template.profile(), "w")
    assert got["problems"] == ["Studio Tasks has no property 'Music Project'"]


# --- a song ---


@pytest.fixture
def song(connected, new_project, monkeypatch):
    """A project, and Music Projects in Notion with its song and two tasks."""
    monkeypatch.setenv("R3V_AUTHOR", "sam")
    monkeypatch.setattr(livecheck, "open_set", lambda root: "")
    s = connected.store
    songs, tasks = music_projects(s)
    page = s.add_row(songs, {"Name": "SONG", "Status": "Session"})
    s.add_row(songs, {"Name": "OTHER", "Status": "Idea"})
    s.add_row(tasks, {"Name": "Finish Verse Lyrics", "Status": "In progress", "Music Project": [page]})
    s.add_row(tasks, {"Name": "Fix Clips in Samples", "Status": "Done", "Music Project": [page]})
    s.add_row(tasks, {"Name": "Someone else's", "Status": "Not started", "Music Project": []})
    root = new_project()
    assert js("init", folder=root)[0] == 0
    js("task", "add", "Record the bridge", folder=root)
    return {"root": root, "page": page, "songs": songs, "tasks": tasks, "store": s, "fake": connected}


def _tasks(root):
    return js("task", folder=root)[1]["result"]["tasks"]


def test_link_suggests_the_page_with_the_same_name_and_brings_its_tasks(song):
    root = song["root"]
    code, r = js("notion", "songs", folder=root)
    assert code == 0 and r["result"]["songs"][0]["title"] == "SONG" and r["result"]["songs"][0]["match"]
    code, r = js("notion", "link", song["page"], folder=root)
    assert code == 0, r
    assert {(t["text"], t["done"]) for t in _tasks(root)} == {
        ("Record the bridge", False), ("Finish Verse Lyrics", False), ("Fix Clips in Samples", True)}
    made = [p for i, p in song["store"].rows(song["tasks"]) if p["Name"] == "Record the bridge"][0]
    assert [song["store"].pages[i].get("icon") for i, p in song["store"].rows(song["tasks"])
            if p["Name"] == "Record the bridge"] == ["icons/verified_blue"]
    assert made == {"Name": "Record the bridge", "Status": "Not started", "Music Project": [song["page"]]}
    st = js("notion", folder=root)[1]["result"]
    assert st["link"]["title"] == "SONG" and st["waiting"] == 0 and st["connection"]["connected"]
    assert "access_token" not in json.dumps(st)


def test_ticking_and_unticking_follow_the_status(song):
    root, s = song["root"], song["store"]
    js("notion", "link", song["page"], folder=root)
    n = [t["text"] for t in _tasks(root)].index("Finish Verse Lyrics") + 1
    js("task", "done", str(n), folder=root)
    js("notion", "sync", folder=root)
    row = [p for _, p in s.rows(song["tasks"]) if p["Name"] == "Finish Verse Lyrics"][0]
    assert row["Status"] == "Done"
    js("task", "undo", str(n), folder=root)
    js("notion", "sync", folder=root)
    assert row["Status"] == "In progress"  # (back to what it was)


def test_notion_wins_on_what_changed_there(song):
    root, s = song["root"], song["store"]
    js("notion", "link", song["page"], folder=root)
    for _, p in s.rows(song["tasks"]):
        if p["Name"] == "Finish Verse Lyrics":
            p.update({"Name": "Finish Verse 2 Lyrics", "Status": "Done"})
    s.add_row(song["tasks"], {"Name": "Bounce stems", "Status": "Not started", "Music Project": [song["page"]]})
    code, r = js("notion", "sync", folder=root)
    assert r["result"]["added"] == 1
    got = {t["text"]: t["done"] for t in _tasks(root)}
    assert got["Finish Verse 2 Lyrics"] is True and got["Bounce stems"] is False and "Finish Verse Lyrics" not in got


def test_a_saved_version_is_a_comment_and_milestones_move_the_card_only_when_on(song):
    root, s = song["root"], song["store"]
    js("notion", "link", song["page"], folder=root)
    js("commit", "-m", "drop finally hits", folder=root)
    js("notion", "sync", folder=root)
    assert s.comments[-1][0] == song["page"] and s.comments[-1][1].startswith("drop finally hits")
    js("tag", "HEAD", "Mix", folder=root)
    js("notion", "sync", folder=root)
    assert s.pages[song["page"]]["props"]["Status"] == "Session"  # (off by default)
    js("notion", "set", "--milestones", "on", "--comments", "off", folder=root)
    js("tag", "HEAD", "Master", folder=root)
    write(root, "notes.txt", "more")
    js("commit", "-m", "louder", folder=root)
    js("notion", "sync", folder=root)
    assert s.pages[song["page"]]["props"]["Status"] == "Mastering"
    assert not any("louder" in c for _, c in s.comments)


def test_offline_keeps_what_waits_and_a_slow_down_is_waited_out(song, monkeypatch):
    root, s, fake = song["root"], song["store"], song["fake"]
    js("notion", "link", song["page"], folder=root)
    monkeypatch.setenv("DCM_NOTION_MCP", "http://127.0.0.1:9")  # (nothing there)
    js("task", "add", "Vocal comp", folder=root)
    code, r = js("notion", "sync", folder=root)
    assert r["result"]["left"] == 1 and r["result"]["error"]["code"] == "notion_offline"
    assert js("notion", folder=root)[1]["result"]["waiting"] == 1
    monkeypatch.setenv("DCM_NOTION_MCP", fake.url)
    fake.fail["notion-create-pages"] = ["rate"]
    code, r = js("notion", "sync", folder=root)
    assert r["result"]["sent"] == 1 and r["result"]["left"] == 0
    assert [p["Name"] for _, p in s.rows(song["tasks"])].count("Vocal comp") == 1


def test_create_song_when_asked(song, new_project):
    root = new_project("Night Bus Project")
    js("init", folder=root)
    code, r = js("notion", "link", "--create", folder=root)
    assert code == 0, r
    made = song["store"].pages[r["result"]["link"]["song"]]["props"]
    assert made == {"Name": "NIGHT BUS", "Status": "Idea", "Project Type": "Song"}
    assert song["store"].pages[r["result"]["link"]["song"]]["icon"] == "icons/music-album_blue"


def test_your_own_template(connected, new_project, monkeypatch):
    monkeypatch.setattr(livecheck, "open_set", lambda root: "")
    s = connected.store
    songs, tasks = music_projects(s, renamed=True)
    page = s.add_row(songs, {"Title": "Song", "Stage": "Idea"})
    s.add_row(tasks, {"Task": "Write hook", "State": "Not started", "Song": [page]})
    mine = {"name": "Mine", "songs": {"database": "Songs", "title": "Title", "status": "Stage", "new": {"Stage": "Idea"}},
            "tasks": {"database": "To-dos", "title": "Task", "status": "State", "song": "Song",
                      "new_status": "Not started", "done": "Done"}}
    template.save_profile(mine)
    root = new_project()
    js("init", folder=root)
    code, r = js("notion", "link", page, "--profile", "Mine", folder=root)
    assert code == 0, r
    assert [t["text"] for t in _tasks(root)] == ["Write hook"]
    js("task", "done", "1", folder=root)
    js("notion", "sync", folder=root)
    assert [p for _, p in s.rows(tasks)][0]["State"] == "Done"


def test_nothing_reaches_notion_unless_linked(fake, new_project, monkeypatch):
    monkeypatch.setattr(livecheck, "open_set", lambda root: "")
    root = new_project()
    js("init", folder=root)
    js("task", "add", "x", folder=root)
    js("commit", "-m", "v", folder=root)
    js("tag", "HEAD", "Mix", folder=root)
    assert fake.requests == 0
    code, r = js("notion", folder=root)
    assert code == 0 and r["result"] == {"connection": {"connected": False}}


def test_more_than_100_tasks_and_no_row_queries(song):
    """Rows are read through a view (the fake, like Notion's free plan, refuses
    row and SQL queries), 100 at a time, past the first 100."""
    root, s = song["root"], song["store"]
    for i in range(130):
        s.add_row(song["tasks"], {"Name": f"Bulk {i:03d}", "Status": "Not started", "Music Project": [song["page"]]})
    code, r = js("notion", "link", song["page"], folder=root)
    assert code == 0, r
    assert len(_tasks(root)) == 133
    assert "notion-query-data-sources" in song["fake"].calls


def test_a_database_with_only_filtered_views_gets_one_to_read(song):
    s = song["store"]
    s.sources[song["tasks"]]["views"] = [{"id": "00000000-0000-4000-8000-0000000000aa", "name": "Mine", "type": "board",
                                          "configure": 'FILTER "Status" = "In progress"'}]
    code, r = js("notion", "link", song["page"], folder=song["root"])
    assert code == 0, r
    assert [v["name"] for v in s.sources[song["tasks"]]["views"]] == ["Mine", "DAW Commit"]
    assert len(_tasks(song["root"])) == 3


def test_the_query_allowance_used_up_is_said_and_changes_wait(song):
    root, fake = song["root"], song["fake"]
    js("notion", "link", song["page"], folder=root)
    js("task", "add", "Vocal comp", folder=root)
    fake.fail["notion-query-data-sources"] = ["usage"]
    code, r = js("notion", "sync", folder=root)
    assert r["result"]["error"]["code"] == "notion_rate_limited", r
    assert "resets in about 55 min" in r["result"]["error"]["message"]
    assert js("notion", folder=root)[1]["result"]["waiting"] == 0  # (the task went; only reading back waits)
    assert js("notion", "sync", folder=root)[1]["result"]["pulled"] == 4


def test_status_fills_in_the_workspace_name_when_it_is_missing(connected):
    from dawcommit.notion import keys
    c = keys.load()
    c["workspace"] = ""
    keys.save(c)
    code, r = js("notion")
    assert code == 0 and r["result"]["connection"]["workspace"], r
    assert keys.load()["workspace"] == r["result"]["connection"]["workspace"]



def test_a_stage_is_the_task_type_both_ways(song):
    root, s = song["root"], song["store"]
    s.sources[song["tasks"]]["props"]["Task Type"] = {
        "type": "select", "options": [{"name": n} for n in ("Recording", "Editing", "Mixing", "Mastering", "Admin")]}
    js("task", "stage", "1", "Mixing", folder=root)  # (before linking: it goes when the task is made)
    js("notion", "link", song["page"], folder=root)
    row = [p for i, p in s.rows(song["tasks"]) if p["Name"] == "Record the bridge"][0]
    assert row["Task Type"] == "Mixing"
    js("task", "stage", "1", "Mastering", folder=root)
    js("notion", "sync", folder=root)
    assert row["Task Type"] == "Mastering"
    js("task", "stage", "1", "none", folder=root)
    js("notion", "sync", folder=root)
    assert row["Task Type"] is None
    lyr = [p for i, p in s.rows(song["tasks"]) if p["Name"] == "Finish Verse Lyrics"][0]
    lyr["Task Type"] = "Editing"  # (changed in Notion)
    js("notion", "sync", folder=root)
    assert {t["text"]: t.get("stage") for t in _tasks(root)}["Finish Verse Lyrics"] == "Editing"
    js("notion", "sync", folder=root)  # (and not changed back by the next sync)
    assert lyr["Task Type"] == "Editing"


def test_without_a_task_type_stages_stay_here(song):
    root, s = song["root"], song["store"]
    js("task", "stage", "1", "Mixing", folder=root)
    code, r = js("notion", "link", song["page"], folder=root)
    assert code == 0, r
    row = [p for i, p in s.rows(song["tasks"]) if p["Name"] == "Record the bridge"][0]
    assert "Task Type" not in row
    assert {t["text"]: t.get("stage") for t in _tasks(root)}["Record the bridge"] == "Mixing"


def test_an_engine_with_its_own_settings_folder_keeps_its_own_key(monkeypatch, tmp_path):
    from dawcommit.notion import keys

    monkeypatch.delenv("DCM_CONFIG_DIR", raising=False)
    real = keys.path()  # (the plug-in's)
    assert real.endswith(os.path.join("DAW Commit", "notion-key.json")) or real.endswith(os.path.join("daw-commit", "notion-key.json"))
    monkeypatch.setenv("DCM_CONFIG_DIR", str(tmp_path / "a"))
    a = keys.path()
    monkeypatch.setenv("DCM_CONFIG_DIR", str(tmp_path / "b"))
    assert a != keys.path() and real not in (a, keys.path())  # (never the real one)


def _task_type(s, song):
    s.sources[song["tasks"]]["props"]["Task Type"] = {
        "type": "select", "options": [{"name": n, "color": c} for n, c in
                                      (("Recording", "orange"), ("Mixing", "blue"), ("Admin", "yellow"))]}


def test_a_new_stage_is_added_to_the_task_type_once(song):
    root, s, fake = song["root"], song["store"], song["fake"]
    _task_type(s, song)
    js("stages", "add", "Sound design", "--color", "#3fbf6f")
    js("task", "stage", "1", "Sound design", folder=root)
    js("notion", "link", song["page"], folder=root)
    row = [p for i, p in s.rows(song["tasks"]) if p["Name"] == "Record the bridge"][0]
    assert row["Task Type"] == "Sound design"
    opts = {o["name"]: o["color"] for o in s.sources[song["tasks"]]["props"]["Task Type"]["options"]}
    assert opts == {"Recording": "orange", "Mixing": "blue", "Admin": "yellow", "Sound design": "green"}  # (the others kept)
    js("task", "--stage", "Sound design", "add", "pads", folder=root)
    js("notion", "sync", folder=root)
    assert len(fake.altered) == 1  # (added once)


def test_a_renamed_stage_moves_the_songs_tasks_in_notion(song):
    root, s = song["root"], song["store"]
    _task_type(s, song)
    js("task", "stage", "1", "Mixing", folder=root)
    js("notion", "link", song["page"], folder=root)
    from dawcommit.server import registry

    registry.add(root)
    code, r = js("stages", "rename", "Mixing", "Mix down")
    assert code == 0 and r["result"]["songs"][0]["count"] == 1
    js("notion", "sync", folder=root)
    row = [p for i, p in s.rows(song["tasks"]) if p["Name"] == "Record the bridge"][0]
    assert row["Task Type"] == "Mix down"
    names = [o["name"] for o in s.sources[song["tasks"]]["props"]["Task Type"]["options"]]
    assert "Mixing" in names and "Mix down" in names  # (the old option stays, for you to delete there)
    js("notion", "sync", folder=root)
    assert {t["text"]: t.get("stage") for t in _tasks(root)}["Record the bridge"] == "Mix down"  # (not changed back)


def test_a_stage_notion_wont_take_is_left_out_and_the_rest_syncs(song):
    root, s = song["root"], song["store"]
    _task_type(s, song)
    js("stages", "add", "Bass, drums")  # (Notion's option names can't have a comma)
    js("task", "stage", "1", "Bass, drums", folder=root)
    code, r = js("notion", "link", song["page"], folder=root)
    assert code == 0, r
    row = [p for i, p in s.rows(song["tasks"]) if p["Name"] == "Record the bridge"][0]
    assert row.get("Task Type") is None and row["Status"] == "Not started"
    assert {t["text"]: t.get("stage") for t in _tasks(root)}["Record the bridge"] == "Bass, drums"
    # (another new stage in the same sync still goes, and the one left out is named)
    js("stages", "add", "Sound design")
    js("task", "--stage", "Bass, drums", "add", "Layer the drums", folder=root)
    js("task", "--stage", "Sound design", "add", "Design the riser", folder=root)
    code, r = js("notion", "sync", folder=root)
    assert code == 0, r
    rows = {p["Name"]: p for i, p in s.rows(song["tasks"])}
    assert rows["Design the riser"]["Task Type"] == "Sound design"
    assert rows["Layer the drums"].get("Task Type") is None
    assert list(r["result"]["stages_left_out"]) == ["Bass, drums"]
    assert "comma" in r["result"]["stages_left_out"]["Bass, drums"]
    # (kept with the link while a task has it, for the window; gone once no task has it)
    code, st = js("notion", folder=root)
    assert list(st["result"]["link"]["stages_left_out"]) == ["Bass, drums"]
    for t in _tasks(root):
        if t.get("stage") == "Bass, drums":
            js("task", "stage", str(_tasks(root).index(t) + 1), "Sound design", folder=root)
    js("notion", "sync", folder=root)
    code, st = js("notion", folder=root)
    assert "stages_left_out" not in st["result"]["link"]


def test_a_milestone_moves_the_card_where_the_list_says(song):
    root, s = song["root"], song["store"]
    js("notion", "link", song["page"], folder=root)
    js("notion", "set", "--milestones", "on", folder=root)
    js("commit", "-m", "v1", folder=root)
    js("milestones", "add", "Vocals done")
    js("milestones", "status", "Vocals done", "In progress")
    js("tag", "HEAD", "Vocals done", folder=root)
    js("notion", "sync", folder=root)
    assert s.pages[song["page"]]["props"]["Status"] == "In progress"
    js("milestones", "status", "Mix", "none")  # (the template's Mix -> Mixing, turned off here)
    js("tag", "HEAD", "Mix", folder=root)
    js("notion", "sync", folder=root)
    assert s.pages[song["page"]]["props"]["Status"] == "In progress"


def test_a_colour_gets_the_nearest_notion_colour():
    from dawcommit.notion.backend import notion_color

    got = {c: notion_color(c) for c in ("#ff9a76", "#93b2ff", "#ff7ad9", "#f2c46d", "#b7adc9", "#3fbf6f", "#e5484d",
                                         "#7a4a1c", "#a678ff", "nope")}
    assert got == {"#ff9a76": "orange", "#93b2ff": "blue", "#ff7ad9": "pink", "#f2c46d": "yellow", "#b7adc9": "gray",
                   "#3fbf6f": "green", "#e5484d": "red", "#7a4a1c": "brown", "#a678ff": "purple", "nope": "default"}


def test_a_task_removed_here_stays_in_notion_and_isnt_brought_back(song):
    root, s = song["root"], song["store"]
    js("notion", "link", song["page"], folder=root)
    n = [t["text"] for t in _tasks(root)].index("Record the bridge") + 1
    js("task", "remove", str(n), folder=root)
    for _ in range(2):
        js("notion", "sync", folder=root)
    assert "Record the bridge" not in [t["text"] for t in _tasks(root)]
    assert "Record the bridge" in [p["Name"] for i, p in s.rows(song["tasks"])]  # (left there, for you to delete)


def test_the_key_is_in_a_private_file_in_the_settings_folder_never_in_the_song(connected, kr, new_project):
    import stat
    import sys

    from dawcommit.server.registry import config_dir

    assert os.path.dirname(kr) == config_dir() and keys.load()["access_token"] in open(kr, encoding="utf-8").read()
    if sys.platform != "win32":
        assert stat.S_IMODE(os.stat(kr).st_mode) == 0o600
        os.chmod(kr, 0o644)  # (something loosened it)
        assert keys.load() and stat.S_IMODE(os.stat(kr).st_mode) == 0o600
    root = new_project()
    js("init", folder=root)
    token = keys.load()["access_token"]
    for dirpath, _, files in os.walk(root):
        for name in files:
            with open(os.path.join(dirpath, name), "rb") as f:
                assert token.encode() not in f.read(), name
    keys.clear()
    assert keys.load() is None and not os.path.exists(kr)
