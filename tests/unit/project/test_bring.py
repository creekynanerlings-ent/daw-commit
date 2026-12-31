"""Bringing one track back from an old version (project/bring.py)."""

from __future__ import annotations

import os

import pytest

from dawcommit.als.als import LiveSet
from dawcommit.als.validate import validate
from dawcommit.project.bring import bring, tracks
from dawcommit.project.repo import R3VError


def _edit(repo, fn) -> None:
    p = repo.abs("Song.als")
    s = LiveSet.load(p)
    fn(s)
    s.save(p)


def _drop(*ids: str):
    def fn(s: LiveSet) -> None:
        by = s.track_by_id()
        for i in ids:
            s.tracks_elem().remove(by[i].elem)
    return fn


def _rename(tid: str, name: str):
    def fn(s: LiveSet) -> None:
        t = s.track_by_id()[tid]
        t.elem.need("Name/UserName").set("Value", name)
        t.elem.need("Name/EffectiveName").set("Value", name)
    return fn


def _now(repo) -> LiveSet:
    return LiveSet.load(repo.abs("Song.als"))


def test_lists_a_versions_tracks_and_which_are_still_here(repo):
    first = repo.snapshot("first").id
    _edit(repo, _drop("8"))
    got = tracks(repo, first, "Song.als")
    assert [t["name"] for t in got["tracks"]][:4] == ["MIDI Tracks", "2-Basic Saturated Bass", "3-Vital", "4-80s Beat 90 bpm"]
    beat = next(t for t in got["tracks"] if t["id"] == "8")
    assert beat["here"] is False and beat["kind"] == "AudioTrack"
    assert next(t for t in got["tracks"] if t["id"] == "12")["group"] == "15"


def test_brings_back_a_deleted_track_and_keeps_todays_other_changes(repo):
    first = repo.snapshot("first").id
    _edit(repo, _drop("8"))
    _edit(repo, _rename("14", "Bounce, renamed today"))
    repo.snapshot("today")
    out = bring(repo, first, "Song.als", "8")
    assert out["tracks"] == ["4-80s Beat 90 bpm"] and not out["copy"]
    s = _now(repo)
    names = [t.name for t in s.tracks()]
    assert names.index("4-80s Beat 90 bpm") == names.index("3-Vital") + 1  # (where it was)
    assert "Bounce, renamed today" in names  # (today's change stays)
    assert validate(s) == []


def test_replaces_a_track_thats_still_there(repo):
    first = repo.snapshot("first").id
    _edit(repo, _rename("13", "Vital, edited"))
    _edit(repo, _rename("14", "Bounce, renamed today"))
    bring(repo, first, "Song.als", "3-vital")  # (by its name, any case)
    names = [t.name for t in _now(repo).tracks()]
    assert "3-Vital" in names and "Vital, edited" not in names and "Bounce, renamed today" in names
    assert len(names) == 7


def test_a_group_brings_the_tracks_in_it(repo):
    first = repo.snapshot("first").id
    _edit(repo, _drop("15", "12", "13"))
    out = bring(repo, first, "Song.als", "15")
    assert out["tracks"] == ["MIDI Tracks", "2-Basic Saturated Bass", "3-Vital"]
    s = _now(repo)
    assert s.track_by_id()["12"].group_id == "15" and validate(s) == []


def test_keep_both_adds_a_copy_named_after_the_version(repo):
    first = repo.snapshot("drop finally hits").id
    _edit(repo, _rename("13", "Vital, edited"))
    out = bring(repo, first, "Song.als", "13", keep_both=True)
    assert out["copy"]
    names = [t.name for t in _now(repo).tracks()]
    assert "Vital, edited" in names and "3-Vital (from drop finally hits)" in names
    assert validate(_now(repo)) == []


def test_a_missing_sample_comes_back_and_undo_puts_everything_back(repo):
    first = repo.snapshot("first").id
    s = LiveSet.load(repo.abs("Song.als"))
    used = [sr.relative_path for sr in s.sample_refs() if sr.relative_path_type == "3"]
    assert used
    before = open(repo.abs("Song.als"), "rb").read()
    _edit(repo, _drop("8", "14"))
    edited = open(repo.abs("Song.als"), "rb").read()
    gone = [p for p in used if os.path.exists(repo.abs(p))][0]
    os.remove(repo.abs(gone))
    out = bring(repo, first, "Song.als", "14")
    assert out["samples"] == [gone] and os.path.exists(repo.abs(gone))
    assert open(repo.abs("Song.als"), "rb").read() != before  # (merged, not the old file)
    repo.undo_discard()
    assert open(repo.abs("Song.als"), "rb").read() == edited


def test_refuses_what_it_cant_do(repo):
    first = repo.snapshot("first").id
    with pytest.raises(R3VError, match="no track"):
        bring(repo, first, "Song.als", "Nope")
    with pytest.raises(R3VError, match="isn't in version"):
        bring(repo, first, "Other.als", "8")
    os.remove(repo.abs("Song.als"))
    with pytest.raises(R3VError, match="isn't in the folder now"):
        bring(repo, first, "Song.als", "8")
