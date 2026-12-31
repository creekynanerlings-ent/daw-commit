"""Who changed each track, and when (project/blame.py)."""

from __future__ import annotations

import json
import os

from dawcommit.als.als import LiveSet
from dawcommit.project.blame import FILE, blame


def _rename(repo, tid: str, name: str) -> None:
    p = repo.abs("Song.als")
    s = LiveSet.load(p)
    t = s.track_by_id()[tid]
    t.elem.need("Name/UserName").set("Value", name)
    t.elem.need("Name/EffectiveName").set("Value", name)
    s.save(p)


def _changed(res: dict) -> dict[str, str]:
    return {t["id"]: t["changed"]["title"] for t in res["tracks"]}


def test_each_track_says_the_version_that_last_changed_it(repo):
    repo.snapshot("first")
    _rename(repo, "13", "Vital, brighter")
    repo.snapshot("brighter synth")
    with open(repo.abs("lyrics.txt"), "w") as f:
        f.write("verse")
    repo.snapshot("lyrics")  # (the set didn't change)
    _rename(repo, "8", "Beat, swung")
    repo.snapshot("swing")
    got = _changed(blame(repo, "HEAD", "Song.als"))
    assert got["8"] == "swing" and got["13"] == "brighter synth" and got["12"] == "first"
    assert _changed(blame(repo, "HEAD~1", "Song.als"))["8"] == "first"  # (on the way to an older version)


def test_a_track_added_later_says_where_it_came_in_and_the_cache_is_kept(repo):
    repo.snapshot("first")
    p = repo.abs("Song.als")
    s = LiveSet.load(p)
    copy = s.track_by_id()["8"].elem.clone()
    copy.set("Id", "99")
    s.tracks_elem().insert(0, copy)
    s.save(p)
    repo.snapshot("new beat")
    got = _changed(blame(repo, "HEAD", "Song.als"))
    assert got["99"] == "new beat" and got["8"] == "first"
    with open(os.path.join(repo.dir, FILE)) as f:
        assert len(json.load(f)["sets"]) == 2
    with open(os.path.join(repo.dir, FILE), "w") as f:
        f.write("broken")
    assert _changed(blame(repo, "HEAD", "Song.als")) == got  # (a broken cache: worked out again)
