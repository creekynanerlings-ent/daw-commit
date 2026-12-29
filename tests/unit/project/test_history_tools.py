"""Stars, hiding, restoring files from a version, and version summaries."""

from __future__ import annotations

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
        assert json.load(f)[second.id] == line
    with open(os.path.join(repo.dir, "summaries.json"), "w", encoding="utf-8") as f:
        f.write("{broken")  # (only a cache: made again)
    assert repo.summary(second.id) == line
