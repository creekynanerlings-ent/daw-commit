"""dcm milestones and dcm stages: the lists every song on the computer shares."""

from __future__ import annotations

import json
import os

import pytest

from dawcommit.platform import livecheck
from dawcommit.server import registry, settings

from .test_cli import js


@pytest.fixture
def two(new_project, monkeypatch):
    """Two songs on the app's list, each with a version tagged Mix and a Mixing task."""
    monkeypatch.setenv("R3V_AUTHOR", "sam")
    monkeypatch.setattr(livecheck, "open_set", lambda root: "")
    roots = []
    for name in ("One Project", "Two Project"):
        root = new_project(name)
        assert js("init", folder=root)[0] == 0
        js("commit", "-m", "first", folder=root)
        js("tag", "HEAD", "Mix", folder=root)
        js("task", "--stage", "Mixing", "add", "tame the kick", folder=root)
        js("task", "add", "no stage", folder=root)
        roots.append(root)
    return roots


def _names(kind):
    return [x["name"] for x in js(kind)[1]["result"][kind]]


def test_the_lists_start_with_the_usual_ones_and_old_settings_keep_them():
    assert _names("milestones") == ["Demo", "Arrangement locked", "Mix", "Sent to label", "Master", "Released"]
    assert _names("stages") == ["Recording", "Editing", "Mixing", "Mastering", "Admin"]
    with open(os.path.join(registry.config_dir(), "settings.json"), "w") as f:
        json.dump({"appearance": "light"}, f)  # (a settings file from before the lists)
    s = settings.load()
    assert s["appearance"] == "light" and len(s["milestones"]) == 6 and s["stages"][0]["color"] == "#ff9a76"


def test_add_move_color_remove_and_reset():
    code, r = js("milestones", "add", "Vocals", "done", "--color", "FF8A3D", "--at", "2")
    assert code == 0 and r["result"]["milestones"][1] == {"name": "Vocals done", "color": "#ff8a3d"}
    assert js("milestones", "add", "vocals DONE")[1]["error"]["message"] == '"vocals DONE" is already a milestone'
    js("milestones", "move", "Vocals", "done", "6")
    assert _names("milestones")[5] == "Vocals done"
    code, r = js("stages", "color", "Mixing", "nope")
    assert code != 0 and "isn't a colour" in r["error"]["message"]
    code, r = js("milestones", "remove", "Demo")
    assert r["result"]["removed"] == {"name": "Demo", "color": "#a678ff"} and "Demo" not in _names("milestones")
    js("milestones", "reset")
    assert _names("milestones")[0] == "Demo" and "Vocals done" not in _names("milestones")
    assert js("stages", "status", "Mixing", "x")[0] != 0  # (only milestones have a Notion status)


def test_a_milestone_can_say_which_notion_status_it_moves_the_card_to():
    js("milestones", "status", "Master", "Final")
    js("milestones", "status", "Mix", "none")
    m = {x["name"]: x for x in settings.load()["milestones"]}
    assert m["Master"]["status"] == "Final" and m["Mix"]["status"] == "" and "status" not in m["Demo"]
    js("milestones", "rename", "Master", "Mastered")  # (a rename keeps it)
    assert {x["name"]: x for x in settings.load()["milestones"]}["Mastered"]["status"] == "Final"
    js("milestones", "status", "Mastered", "auto")
    assert "status" not in {x["name"]: x for x in settings.load()["milestones"]}["Mastered"]


def test_renaming_a_milestone_renames_it_in_every_song(two):
    code, r = js("milestones", "rename", "Mix", "Mix v1")
    assert code == 0, r
    assert sorted(s["name"] for s in r["result"]["songs"]) == ["One", "Two"] and r["result"]["skipped"] == []
    for root in two:
        tags = js("tag", folder=root)[1]["result"]["tags"]
        assert [t["name"] for t in tags] == ["Mix v1"]
        assert "Mix v1" in js("tag", folder=root)[1]["result"]["suggested"]


def test_renaming_a_stage_renames_it_on_every_task(two):
    code, r = js("stages", "rename", "Mixing", "Mix down")
    assert code == 0 and [s["count"] for s in r["result"]["songs"]] == [1, 1]
    for root in two:
        assert [t.get("stage") for t in js("task", folder=root)[1]["result"]["tasks"]] == ["Mix down", None]


def test_a_song_that_cant_be_changed_is_left_and_named(two):
    with open(os.path.join(two[1], ".r3v", "labels.json"), "w") as f:
        f.write("{ broken")
    code, r = js("milestones", "rename", "Mix", "Mix v1")
    assert code == 0
    assert [s["name"] for s in r["result"]["songs"]] == ["One"]
    assert [s["name"] for s in r["result"]["skipped"]] == ["Two"] and "can't be read" in r["result"]["skipped"][0]["why"]
    with open(os.path.join(two[1], ".r3v", "labels.json")) as f:
        assert f.read() == "{ broken"  # (left as it was)


def test_a_song_whose_drive_is_gone_is_passed_over(two):
    registry.add(os.path.join(os.path.dirname(two[0]), "Gone Project"))
    code, r = js("milestones", "rename", "Mix", "Mixed")
    assert code == 0 and len(r["result"]["songs"]) == 2 and r["result"]["skipped"] == []


def test_a_tag_can_be_renamed_on_one_version(two):
    root = two[0]
    js("tag", "HEAD", "Demo", folder=root)
    code, r = js("tag", "HEAD", "mix", "--rename", "Rough mix", folder=root)
    assert code == 0 and r["result"]["tags"] == ["Rough mix", "Demo"]
    assert js("tag", "HEAD", "Nope", "--rename", "x", folder=root)[1]["error"]["message"] == 'that version has no tag "Nope"'
    r = js("tag", "HEAD", "Rough mix", "--rename", "Demo", folder=root)[1]  # (onto a tag it has: one Demo)
    assert r["result"]["tags"] == ["Demo"]
