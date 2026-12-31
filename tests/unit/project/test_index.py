# The index file: R3V's index.bin format, both ways.
import os

from hypothesis import given, settings
from hypothesis import strategies as st

from dawcommit.project.index import MAGIC, Entry, Index, decode, encode

from ...conftest import hash_of


def test_round_trip(tmp_path):
    ix = Index(str(tmp_path / "index.bin"))
    p = tmp_path / "kick.wav"
    p.write_bytes(b"kick")
    old = os.stat(p).st_mtime_ns - 10_000_000_000
    os.utime(p, ns=(old, old))  # (older than the time-precision window: see racy_mtime)
    ix.record(str(p), "Samples/kick.wav", hash_of("kick"), 0)
    assert ix.dirty
    ix.save()
    back = Index.load(str(tmp_path))
    e = back.entries["Samples/kick.wav"]
    assert e.size == 4 and e.hash == hash_of("kick") and e.object_size() == 4
    st = os.stat(p)
    assert back.cached("Samples/kick.wav", 4, st.st_mtime_ns) == (hash_of("kick"), 4)
    assert back.cached("Samples/kick.wav", 5, st.st_mtime_ns) is None
    back.forget("Samples/kick.wav")
    assert back.dirty and back.cached("Samples/kick.wav", 4, st.st_mtime_ns) is None


def test_a_file_just_written_is_hashed_again(tmp_path):
    """A file whose time is as new as the index's can't be trusted by its
    time (a change right after could leave it the same); a set can."""
    ix = Index(str(tmp_path / "index.bin"))
    for name in ("kick.wav", "Song.als"):
        (tmp_path / name).write_bytes(b"data")
        ix.record(str(tmp_path / name), name, hash_of(name), 0)
    ix.save()
    back = Index.load(str(tmp_path))
    assert back.cached("kick.wav", 4, os.stat(tmp_path / "kick.wav").st_mtime_ns) is None
    assert back.cached("Song.als", 4, os.stat(tmp_path / "Song.als").st_mtime_ns) == (hash_of("Song.als"), 4)


def test_damaged_is_empty(tmp_path):
    (tmp_path / "index.bin").write_bytes(MAGIC + b"\xff\xff\xff")
    assert Index.load(str(tmp_path)).entries == {}
    (tmp_path / "index.bin").write_bytes(b"not an index")
    assert Index.load(str(tmp_path)).entries == {}


def test_not_a_hash_is_skipped():
    assert decode(encode({"a": Entry(1, 2, "nope")})) == {}


@settings(max_examples=200, deadline=None)
@given(st.dictionaries(st.text(st.characters(blacklist_categories=("Cs",)), min_size=1, max_size=30),
                       st.tuples(st.integers(-(2**62), 2**62), st.integers(-(2**62), 2**62),
                                 st.integers(0, 2**40), st.binary(min_size=32, max_size=32)), max_size=10))
def test_encode_decode(entries):
    es = {k: Entry(s, m, h.hex(), o) for k, (s, m, o, h) in entries.items()}
    assert decode(encode(es)) == es


def test_a_change_within_the_drives_time_precision_is_not_missed(new_project):
    """FAT keeps file times to 2 seconds: a same-size change right after a
    file was hashed can leave its time as it was. Such a file isn't
    trusted by its time, so the change is found."""
    from dawcommit.project import Repo

    root = new_project()
    r = Repo.init(root)
    r.snapshot("first")
    p = os.path.join(root, "notes.txt")
    with open(p, "wb") as f:
        f.write(b"one")
    fat = os.stat(p).st_mtime_ns // 2_000_000_000 * 2_000_000_000  # FAT keeps even seconds
    os.utime(p, ns=(fat, fat))
    r.snapshot("notes")
    st = os.stat(p)
    with open(p, "wb") as f:
        f.write(b"two")  # same size
    os.utime(p, ns=(st.st_atime_ns, st.st_mtime_ns))  # and, as on FAT, the same time
    assert [c.path for c in Repo.open(root).status()] == ["notes.txt"]


def test_racy_times():
    from dawcommit.project.index import racy_mtime

    now = 1_800_000_000_000_000_000
    assert racy_mtime(now - 1_000_000_000, now)        # whole seconds (FAT, HFS+): 3 s
    assert not racy_mtime(now - 4_000_000_000, now)
    assert racy_mtime(now - 10_000_001, now)           # finer: 50 ms
    assert not racy_mtime(now - 60_000_001, now)
