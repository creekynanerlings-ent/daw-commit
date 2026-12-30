# A project sent by someone else could carry a crafted .r3v folder whose
# records name files outside the project. Going back to such a version, or
# backing it up, must never write there.
import copy
import os

import pytest

from dawcommit.project import R3VError, Repo
from dawcommit.project.repo import UnsafePath, join_inside
from dawcommit.store.manifest import FileEntry


@pytest.mark.parametrize("rel", ["../escape.txt", "a/../../escape.txt", "/etc/escape.txt", "./x", "a//b", "", "..", "a/\0b"])
def test_join_inside_refuses_paths_that_leave(tmp_path, rel):
    with pytest.raises(UnsafePath):
        join_inside(str(tmp_path), rel)


@pytest.mark.skipif(os.name != "nt", reason="only Windows reads \\ and drives as paths")
@pytest.mark.parametrize("rel", ["..\\escape.txt", "C:escape.txt", "C:\\escape.txt", "a\\..\\..\\escape.txt"])
def test_join_inside_refuses_windows_paths(tmp_path, rel):
    with pytest.raises(UnsafePath):
        join_inside(str(tmp_path), rel)


def test_join_inside_keeps_ordinary_paths(tmp_path):
    assert join_inside(str(tmp_path), "Samples/Recorded/take 1.wav") == os.path.join(
        str(tmp_path), "Samples", "Recorded", "take 1.wav")
    assert join_inside(str(tmp_path), "..hidden/a..b") == os.path.join(str(tmp_path), "..hidden", "a..b")


def _crafted(r: Repo, base_id: str, rel: str) -> str:
    """A version like base_id, with one more file at rel (written straight
    into the records, as a crafted project would have it)."""
    m = copy.deepcopy(r.load(base_id))
    some = (m.files or [])[0]
    m.files = [*(m.files or []), FileEntry(rel, some.hash, some.size)]
    m.parents, m.message = [base_id], "crafted"
    r.save(m)
    return m.id


@pytest.mark.parametrize("rel", ["../escape.txt", "Samples/../../escape.txt"])
def test_a_crafted_version_writes_nothing_outside(new_project, rel):
    root = new_project()
    r = Repo.init(root)
    first = r.snapshot("first")
    bad = _crafted(r, first.id, rel)
    outside = os.path.join(os.path.dirname(root), "escape.txt")

    with pytest.raises((R3VError, ValueError)):
        r.checkout(bad, True)
    assert not os.path.exists(outside)

    with pytest.raises((R3VError, ValueError)):
        r.export(bad, os.path.join(os.path.dirname(root), "backup"))
    assert not os.path.exists(outside)
