"""Stars, hiding, restoring files from a version, and version summaries."""

from __future__ import annotations

import io
import json
import os
import shutil

import pytest

from dawcommit.project import R3VError

from ...conftest import LIVE, write


def _read(root: str, path: str) -> str:
    with open(os.path.join(root, path), encoding="utf-8") as f:
        return f.read()


def test_stars_and_hiding_change_no_version(repo):
    write(repo.root, "a.txt", "one")
    a = repo.snapshot("one")
    write(repo.root, "a.txt", "two")
    b = repo.snapshot("two")
    before = [m.id for m in repo.log()]
    repo.mark(a.id, "star")
    repo.mark(b.id, "hidden")
    assert repo.labels_of(a.id) == {"star": True} and repo.labels_of(b.id) == {"hidden": True}
    assert [m.id for m in repo.log()] == before
    _, lab = repo.mark(b.id, "hidden", on=False)
    assert lab == {} and b.id not in repo.labels()  # (nothing left behind)


def test_restore_puts_back_one_file_with_undo(repo):
    write(repo.root, "a.txt", "one")
    write(repo.root, "b.txt", "keep")
    first = repo.snapshot("one")
    write(repo.root, "a.txt", "two")
    os.remove(os.path.join(repo.root, "b.txt"))
    repo.snapshot("two")
    write(repo.root, "a.txt", "unsaved idea")
    id, paths = repo.restore_from(first.id, ["a.txt", "b.txt"])
    assert id == first.id and paths == ["a.txt", "b.txt"]
    assert _read(repo.root, "a.txt") == "one" and _read(repo.root, "b.txt") == "keep"  # (a deleted file comes back)
    repo.undo_discard()
    assert _read(repo.root, "a.txt") == "unsaved idea" and not os.path.exists(os.path.join(repo.root, "b.txt"))


def test_restore_a_folder_and_what_it_refuses(repo):
    write(repo.root, "Stems/kick.wav", "k1")
    write(repo.root, "Stems/snare.wav", "s1")
    first = repo.snapshot("one")
    write(repo.root, "Stems/kick.wav", "k2")
    repo.snapshot("two")
    _, paths = repo.restore_from(first.id, ["Stems/"])
    assert paths == ["Stems/kick.wav", "Stems/snare.wav"] and _read(repo.root, "Stems/kick.wav") == "k1"
    with pytest.raises(R3VError, match="isn't in version"):
        repo.restore_from(first.id, ["nope.wav"])
    write(repo.root, "Stems/kick.wav", "k3")  # changed again since the restore
    with pytest.raises(R3VError, match="changed again since it was restored"):
        repo.undo_discard()
    repo.undo_discard(force=True)
    assert _read(repo.root, "Stems/kick.wav") == "k2"


def test_summaries_are_worked_out_once(repo):
    shutil.copy(LIVE / "Split-A.als", os.path.join(repo.root, "Song.als"))
    first = repo.snapshot("one")
    assert repo.summary(first.id) == ""  # (the first version: nothing before it)
    shutil.copy(LIVE / "Split-B.als", os.path.join(repo.root, "Song.als"))
    write(repo.root, "Samples/new.wav", "x")
    second = repo.snapshot("two")
    line = repo.summary(second.id)
    assert line.startswith("Drum: 2 new clips") and line.endswith("more changes")
    with open(os.path.join(repo.dir, "summaries.json"), encoding="utf-8") as f:
        assert json.load(f)["summaries"][second.id] == line
    with open(os.path.join(repo.dir, "summaries.json"), "w", encoding="utf-8") as f:
        f.write("{broken")  # (only a cache: made again)
    assert repo.summary(second.id) == line


def _two_versions(repo):
    shutil.copy(LIVE / "Split-A.als", os.path.join(repo.root, "Song.als"))
    first = repo.snapshot("one")
    shutil.copy(LIVE / "Split-B.als", os.path.join(repo.root, "Song.als"))
    return first, repo.snapshot("two")


def test_names_in_the_sets_are_kept_for_search(repo):
    first, second = _two_versions(repo)
    repo.summarize_versions([second.id, first.id])
    c = repo.summary_cache()
    names = c.names_of(repo.load(second.id))
    assert names is not None and "drum" in names  # (a track of Split-B)
    assert c.names_of(repo.load(first.id)) is not None  # (the first version's set too)
    shutil.copy(LIVE / "Split-B.als", os.path.join(repo.root, "Copy.als"))
    third = repo.snapshot("three")
    assert c.names_of(repo.load(third.id)) is not None  # (the same set: its names are known)


def test_an_old_or_broken_cache_is_made_again(repo):
    _, second = _two_versions(repo)
    path = os.path.join(repo.dir, "summaries.json")
    for bad in ('{"%s": "old format"}' % second.id, '{"format": 2, "summaries": [1], "names": 3, "sets": {"x": 9}}', ""):
        with open(path, "w", encoding="utf-8") as f:
            f.write(bad)
        assert repo.summaries() == {}
        assert repo.summary(second.id).startswith("Drum")


def test_two_writers_keep_each_others_work(repo):
    first, second = _two_versions(repo)
    a, b = repo.summary_cache(), repo.summary_cache()  # (the engine's filler and a command, at once)
    repo.summarize_versions([second.id], cache=a)
    repo.summarize_versions([first.id], cache=b)
    assert set(repo.summaries()) == {first.id, second.id}


def test_summarizing_saves_in_batches_and_stops_when_asked(repo, monkeypatch):
    from dawcommit.project import summaries as mod

    ids = [_two_versions(repo)[1].id]
    for i in range(4):
        write(repo.root, "notes.txt", str(i))
        ids.insert(0, repo.snapshot(f"n{i}").id)
    saves = []
    real = repo._save_cache
    monkeypatch.setattr(repo, "_save_cache", lambda c: (saves.append(len(c.summaries)), real(c)))
    clock = iter(range(0, 100, 3))
    monkeypatch.setattr(mod.time, "monotonic", lambda: next(clock))
    asked = []
    done = repo.summarize_versions(ids, budget=2, stop=lambda: (asked.append(1), len(asked) > 3)[1])
    assert done == 3 and len(saves) >= 2  # (saved along the way, and what was done when it stopped)
    assert len(repo.summaries()) == 3
    assert repo.summarize_versions(ids) == 2  # (only what's left)


def test_a_search_reads_no_set(repo, monkeypatch):
    from dawcommit.cli import main as climain
    from dawcommit.project.summaries import LiveSet

    first, second = _two_versions(repo)
    parsed = []
    real = LiveSet.from_gzip
    monkeypatch.setattr(LiveSet, "from_gzip", classmethod(lambda cls, d: (parsed.append(1), real(d))[1]))
    out = io.StringIO()
    assert climain.main(["-C", repo.root, "log", "--search", "drum", "--json"], stdout=out) == 0
    res = json.loads(out.getvalue())["result"]
    assert parsed == [] and res["versions"] == [] and res["unsummarized"] == 1
    repo.summarize_versions([second.id, first.id])
    out = io.StringIO()
    parsed.clear()
    assert climain.main(["-C", repo.root, "log", "--search", "drum", "--json"], stdout=out) == 0
    res = json.loads(out.getvalue())["result"]
    assert parsed == [] and [v["id"] for v in res["versions"]] == [second.id] and "unsummarized" not in res
    out = io.StringIO()  # (a device's own name, not Live's type for it)
    assert climain.main(["-C", repo.root, "log", "--search", "909 core", "--json"], stdout=out) == 0
    assert [v["id"] for v in json.loads(out.getvalue())["result"]["versions"]] == [second.id]
