# Ported from R3V internal/project tests that run on one computer
# (case_test, goto_test, renames_test, mergebase_test, files_test, ...),
# plus this port's own (local branches).
import json
import os
import shutil
import threading
import time

import pytest

from dawcommit.als.als import LiveSet
from dawcommit.project import (
    Busy,
    Dirty,
    NothingToSnapshot,
    NotRepo,
    OlderVersion,
    R3VError,
    Repo,
    SwitchUnfinished,
    UnknownKind,
)
from dawcommit.project.checkout import SWITCHING_FILE
from dawcommit.store import manifest as mf
from dawcommit.store.manifest import Manifest
from dawcommit.store.store import hash_file

from ...conftest import LIVE, assert_clean, read, write

LYRICS = "line 1\nline 2\nline 3\nline 4\nline 5\nline 6\nline 7\nline 8\n"


def snap(r: Repo, msg: str) -> Manifest:
    return r.snapshot(msg)


# --- init, open, config ---


def test_init_and_open(new_project, monkeypatch, tmp_path):
    monkeypatch.setenv("R3V_AUTHOR", "yi")
    root = new_project()
    r = Repo.init(root)
    assert r.config.name == "Song" and r.config.author == "yi" and len(r.config.project_id) == 32
    with pytest.raises(R3VError, match="already"):
        Repo.init(root)
    sub = os.path.join(root, "Samples")
    assert Repo.open(sub).root == root  # searching upward
    with pytest.raises(NotRepo):
        Repo.open(str(tmp_path))
    empty = tmp_path / "empty"
    empty.mkdir()
    with pytest.raises(UnknownKind):
        Repo.init(str(empty))


def test_config_keeps_unknown_fields(repo):
    """Fields a newer R3V wrote stay when the config is written again."""
    p = os.path.join(repo.dir, "config.json")
    data = json.load(open(p))
    data["future"] = {"a": [1, "<x>"]}
    data["workspace_id"] = "w1"
    open(p, "w").write(json.dumps(data))
    r = Repo.open(repo.root)
    r.config.tip = ""
    r.save_config()
    back = json.load(open(p))
    assert back["future"] == {"a": [1, "<x>"]} and back["workspace_id"] == "w1"
    assert list(back)[:3] == ["project_id", "name", "author"] and "tip" not in back
    assert "\\u003cx\\u003e" in open(p).read()  # written as Go writes it


# --- committing, status ---


def test_first_commit_and_status(repo):
    changes = repo.status()
    assert {c.status for c in changes} == {"added"}
    paths = {c.path for c in changes}
    assert "Song.als" in paths and not any(p.startswith("Backup/") for p in paths)  # Live's litter
    m = snap(repo, "first")
    assert m.parents == [] and m.branch == "main" and m.file_count == len(paths)
    assert repo.head() == m.id and repo.latest() == m.id
    assert_clean(repo)
    with pytest.raises(NothingToSnapshot):
        snap(repo, "again")
    # Its record is R3V's: parsed back by id, its trees there.
    data = open(repo.snapshot_path(m.id), "rb").read()
    assert mf.id_of(data) == m.id and repo.load(m.id).files == m.files


def test_set_change_has_a_set_diff(repo):
    snap(repo, "first")
    shutil.copy(LIVE / "Split-A.als", os.path.join(repo.root, "Song.als"))
    (c,) = repo.status()
    assert c.path == "Song.als" and c.status == "modified"
    assert c.set_diff is not None and not c.set_diff.empty()


def test_untracked_and_deleted(repo):
    write(repo.root, "notes.txt", "x")
    snap(repo, "first")
    os.remove(os.path.join(repo.root, "notes.txt"))
    assert [(c.path, c.status) for c in repo.status()] == [("notes.txt", "deleted")]
    write(repo.root, "notes.txt", "x")
    write(repo.root, ".r3v.yaml", 'rules:\n  - ignore: "notes.txt"\n')
    repo.forget_profile()
    got = {c.path: c.status for c in repo.status()}
    assert got == {".r3v.yaml": "added", "notes.txt": "untracked"}


@pytest.mark.skipif(os.name == "nt", reason="Windows names can't hold a line break")
def test_macos_folder_icon_is_left_out(repo):
    """A folder with a custom icon (Finder, Google Drive) has an "Icon\r"
    file: it used to stop the first commit."""
    write(repo.root, "Icon\r", "")
    write(repo.root, "Samples/Icon\r", "")
    assert not any(c.path.startswith("Icon") or c.path.endswith("/Icon\r") for c in repo.status())
    m = snap(repo, "first")
    assert not any("Icon" in f.path for f in m.files)


def test_broken_rules_refuse_commits(repo):
    write(repo.root, ".r3v.yaml", "rules:\n  - nope: x\n")
    repo.forget_profile()
    assert repo.status()  # still shows what changed
    with pytest.raises(R3VError, match="r3v.yaml"):
        snap(repo, "x")


def test_commit_only_some_paths(repo):
    snap(repo, "first")
    write(repo.root, "a.txt", "a")
    write(repo.root, "b.txt", "b")
    repo.only = ["a.txt"]
    m = snap(repo, "only a")
    repo.only = None
    assert "a.txt" in m.file_map() and "b.txt" not in m.file_map()
    assert [(c.path, c.status) for c in repo.status()] == [("b.txt", "added")]


def test_moves_in_status_and_history(repo):
    root = repo.root
    write(root, "Samples/kick.wav", "RIFF kick")
    write(root, "Notes/lyrics.txt", LYRICS)
    write(root, "Art/cover.bin", "\x00\x01 cover")
    first = snap(repo, "first")
    os.makedirs(os.path.join(root, "Drums"))
    os.rename(os.path.join(root, "Samples/kick.wav"), os.path.join(root, "Drums/kick.wav"))
    os.makedirs(os.path.join(root, "Words"))
    os.rename(os.path.join(root, "Notes/lyrics.txt"), os.path.join(root, "Words/lyrics.txt"))
    write(root, "Words/lyrics.txt", LYRICS.replace("line 3", "line three"))
    os.rename(os.path.join(root, "Art/cover.bin"), os.path.join(root, "Art/front.bin"))
    write(root, "Art/front.bin", "\x00\x02 cover v2")
    got = {c.path: c for c in repo.status()}
    assert (got["Drums/kick.wav"].status, got["Drums/kick.wav"].from_, got["Drums/kick.wav"].edited) == \
        ("renamed", "Samples/kick.wav", False)
    assert (got["Words/lyrics.txt"].status, got["Words/lyrics.txt"].from_, got["Words/lyrics.txt"].edited) == \
        ("renamed", "Notes/lyrics.txt", True)
    assert "Samples/kick.wav" not in got, "a move is one change"
    assert got["Art/front.bin"].status == "added" and got["Art/cover.bin"].status == "deleted"
    # Committing the move: both paths go together.
    repo.only = ["Drums/kick.wav", "Samples/kick.wav"]
    second = snap(repo, "move the kick")
    repo.only = None
    fm = second.file_map()
    assert "Drums/kick.wav" in fm and "Samples/kick.wav" not in fm and "Notes/lyrics.txt" in fm
    (vc,) = repo.version_changes(second.id)
    assert (vc.status, vc.from_) == ("renamed", "Samples/kick.wav")
    snap(repo, "the rest")
    # The file's history goes back through the move.
    hist = repo.file_history("Words/lyrics.txt")
    assert [(h["status"], h["path"]) for h in hist] == [("renamed", "Words/lyrics.txt"), ("added", "Notes/lyrics.txt")]
    assert hist[1]["version"].id == first.id and hist[0]["from"] == "Notes/lyrics.txt"
    # An old version comes back under today's name.
    repo.restore_file("Words/lyrics.txt", first.id, source="Notes/lyrics.txt")
    assert read(root, "Words/lyrics.txt") == LYRICS


# --- history ---


def _mk(r: Repo, n: list[int], *parents: str) -> str:
    n[0] += 1
    m = Manifest(parents=list(parents), author="yi", time=f"2026-10-12T10:{n[0]:02d}:00Z", message=f"v{n[0]}", files=[])
    r.save(m)
    return m.id


def test_merge_base_after_merging_both_ways(repo):
    """The base is the nearest common ancestor: one no other common ancestor
    descends from."""
    n = [0]
    m1 = _mk(repo, n)
    l1 = _mk(repo, n, m1)
    m2 = _mk(repo, n, m1, l1)
    m3 = _mk(repo, n, m2)
    l2 = _mk(repo, n, l1, m3)
    l3 = _mk(repo, n, l2)
    for a, b, want in ((m3, l3, m3), (l3, m3, m3), (m2, l1, l1), (m1, l1, m1), (l3, l3, l3)):
        assert repo.merge_base(a, b) == want
    # Criss-cross: two bases neither descends from; the newer is taken.
    x1, y1 = _mk(repo, n, m1), _mk(repo, n, m1)
    x2, y2 = _mk(repo, n, x1, y1), _mk(repo, n, y1, x1)
    assert repo.merge_base(x2, y2) == y1


def test_log_order_and_resolve(repo):
    a = snap(repo, "a")
    write(repo.root, "x.txt", "x")
    b = snap(repo, "b")
    assert [m.id for m in repo.log()] == [b.id, a.id]
    assert repo.resolve("HEAD") == b.id and repo.resolve("HEAD~1") == a.id and repo.resolve(b.id[:8]) == b.id
    with pytest.raises(R3VError, match="not that long"):
        repo.resolve("HEAD~5")
    with pytest.raises(R3VError, match="unknown"):
        repo.resolve("ffffffff")
    assert [m.id for m in repo.first_parent(b.id)] == [b.id, a.id]


def test_reformatted_record_is_put_back(repo):
    """A code formatter run over .r3v lays a record out again: it is put back
    byte for byte, its id proving it."""
    m = snap(repo, 'Add <rules> & "notes"')
    p = repo.snapshot_path(m.id)
    original = open(p, "rb").read()
    open(p, "wb").write(original.replace(b"\n", b"\r\n"))
    fresh = Repo.open(repo.root)
    assert fresh.load(m.id).message == m.message
    assert open(p, "rb").read() == original


# --- goto, checkout, export ---


def test_goto_older_version_and_back(repo):
    v1 = snap(repo, "v1")
    shutil.copy(LIVE / "Split-A.als", os.path.join(repo.root, "Song.als"))
    v2 = snap(repo, "v2")
    repo.goto(v1.id[:8], False)
    assert repo.head() == v1.id
    assert_clean(repo)  # the files are v1's (sets relinked for this computer)
    assert repo.on_older_version() and repo.latest() == v2.id
    assert Repo.open(repo.root).on_older_version()  # remembered
    assert len(repo.log()) == 2
    with pytest.raises(OlderVersion):
        snap(repo, "x")
    repo.goto("latest", True)
    assert not repo.on_older_version() and repo.head() == v2.id
    assert_clean(repo)


def test_keep_this_version(repo):
    v1 = snap(repo, "v1")
    shutil.copy(LIVE / "Split-A.als", os.path.join(repo.root, "Song.als"))
    v2 = snap(repo, "v2")
    repo.goto(v1.id, False)
    v3 = repo.keep_this_version("back to v1")
    assert not repo.on_older_version() and v3.parents == [v2.id]
    assert v3.file_map()["Song.als"] == v1.file_map()["Song.als"]
    assert len(repo.log()) == 3


def test_case_only_rename_survives_checkout(repo):
    root = repo.root
    write(root, "Kick.wav", "kick")
    a = snap(repo, "upper")
    os.rename(os.path.join(root, "Kick.wav"), os.path.join(root, "kick-tmp"))
    os.rename(os.path.join(root, "kick-tmp"), os.path.join(root, "kick.wav"))
    b = snap(repo, "lower")
    repo.goto(a.id, False)
    assert "Kick.wav" in os.listdir(root)
    repo.goto(b.id, False)
    assert "kick.wav" in os.listdir(root)


def test_read_only_files_dont_stop_checkout(repo):
    root = repo.root
    p = os.path.join(root, "Kick.wav")
    write(root, "Kick.wav", "kick")
    a = snap(repo, "a")
    write(root, "Kick.wav", "kick 2")
    write(root, "Snare.wav", "snare")
    b = snap(repo, "b")
    os.chmod(p, 0o444)
    os.chmod(os.path.join(root, "Snare.wav"), 0o444)
    try:
        repo.goto(a.id, False)
        repo.goto(b.id, False)
        repo.restore_file("Kick.wav", a.id)
        assert read(root, "Kick.wav") == "kick"
    finally:
        for f in ("Kick.wav", "Snare.wav"):
            if os.path.exists(os.path.join(root, f)):
                os.chmod(os.path.join(root, f), 0o644)


def test_project_lock(repo):
    snap(repo, "first")
    unlock = repo.lock(0)
    other = Repo.open(repo.root)
    with pytest.raises(Busy) as e:
        other.lock(0.2)
    assert e.value.holder and e.value.holder["pid"] == os.getpid()
    threading.Timer(0.15, unlock).start()
    other.lock(2)()
    assert_clean(repo)  # the lock file isn't a project file


def test_unfinished_switch(repo):
    root = repo.root
    a = snap(repo, "a")
    write(root, "x.wav", "x")
    b = snap(repo, "b")
    repo.goto(a.id, False)
    assert repo.unfinished_switch() == ""
    # Something in the way of x.wav: the switch stops.
    os.makedirs(os.path.join(root, "x.wav", "in the way"))
    with pytest.raises(R3VError):  # (a folder where a file must go)
        repo.checkout(b.id, True)
    assert repo.unfinished_switch() == b.id
    with pytest.raises(SwitchUnfinished):
        snap(repo, "half")
    shutil.rmtree(os.path.join(root, "x.wav"))
    repo.recover_switch()
    assert repo.unfinished_switch() == "" and repo.head() == a.id
    assert_clean(repo)
    repo.checkout(b.id, False)
    assert_clean(repo)
    # A record left for the version the project is on is stale: dropped.
    open(os.path.join(repo.dir, SWITCHING_FILE), "w").write(repo.head() + "\n")
    assert repo.unfinished_switch() == ""


def test_checkout_refuses_changes(repo):
    a = snap(repo, "a")
    write(repo.root, "new.txt", "x")
    with pytest.raises(Dirty):
        repo.checkout(a.id, False)


def _with_external_sample(root: str, tmp_path) -> str:
    ext_dir = tmp_path / "My Samples"
    ext_dir.mkdir()
    ext = ext_dir / "kick.wav"
    ext.write_bytes(b"RIFF-kick")
    s = LiveSet.load(os.path.join(root, "Song.als"))
    for fr in s.root.iter("FileRef"):
        if "Bounce" in fr.val("RelativePath", ""):
            fr.find("RelativePathType").set("Value", "1")
            fr.find("RelativePath").set("Value", os.path.relpath(ext, root).replace(os.sep, "/"))
            fr.find("Path").set("Value", str(ext).replace(os.sep, "/"))
    s.save(os.path.join(root, "Song.als"))
    return str(ext)


def test_external_samples_kept_and_exported(new_project, monkeypatch, tmp_path):
    monkeypatch.setenv("R3V_AUTHOR", "yi")
    root = new_project()
    ext = _with_external_sample(root, tmp_path)
    r = Repo.init(root)
    v1 = snap(r, "with external")
    assert [e.path for e in v1.external] == [ext.replace(os.sep, "/")] and r.store.has(v1.external[0].hash)
    out = tmp_path / "out" / r.export_name(v1)
    r.export(v1.id, str(out))
    assert out.name.startswith("Song (")
    assert not (out / ".r3v").exists()
    assert (out / "Samples" / "Imported" / "kick.wav").read_bytes() == b"RIFF-kick"
    for ref in LiveSet.load(str(out / "Song.als")).sample_refs():
        if ref.path and not ref.pack:
            assert ref.path.startswith(str(out).replace(os.sep, "/") + "/"), ref.path
    with pytest.raises(R3VError, match="not empty"):
        r.export(v1.id, str(out))
    assert_clean(r)
    # The sample gone from this computer: a checkout puts a copy in .r3v and
    # points the set at it.
    os.remove(ext)
    shutil.copy(LIVE / "Split-A.als", os.path.join(root, "Song.als"))
    snap(r, "v2")
    r.goto(v1.id, False)
    cached = r.external_cache_path(v1.external[0])
    assert open(cached, "rb").read() == b"RIFF-kick"
    paths = [x.path for x in LiveSet.load(os.path.join(root, "Song.als")).sample_refs()]
    assert cached.replace(os.sep, "/") in paths
    assert_clean(r)  # relinked, the set still stands for v1's


def test_a_relinked_set_copied_elsewhere_still_stands_for_its_version(repo, tmp_path):
    """A switch points a set's samples at this project (relinking), and the
    index maps the rewritten file to its version. Copied (or synced) to
    another folder, the file's times change and it's hashed again: it must
    still count as that version's set, not as changed with nothing in it."""
    v1 = snap(repo, "v1")
    shutil.copy(LIVE / "Split-A.als", os.path.join(repo.root, "Song.als"))
    snap(repo, "v2")
    repo.goto(v1.id, False)
    song = os.path.join(repo.root, "Song.als")
    assert hash_file(song)[0] != v1.file_map()["Song.als"].hash  # (relinked: other bytes)
    copy = str(tmp_path / "copied" / "Song Project")
    shutil.copytree(repo.root, copy)  # (new file times)
    later = time.time() + 5
    os.utime(os.path.join(copy, "Song.als"), (later, later))
    r = Repo.open(copy)
    assert_clean(r)
    assert r.quick_changes() == 0  # (the index learned it)
    # A real change still shows.
    s = LiveSet.load(os.path.join(copy, "Song.als"))
    s.tracks()[0].elem.need("Name/EffectiveName").set("Value", "Renamed")
    s.save(os.path.join(copy, "Song.als"))
    assert [(c.path, c.status) for c in r.status()] == [("Song.als", "modified")]


def test_discard(repo):
    snap(repo, "a")
    write(repo.root, "new.txt", "x")
    os.remove(os.path.join(repo.root, "Song.als"))
    repo.discard_changes(repo.status())
    assert_clean(repo)
    assert not os.path.exists(os.path.join(repo.root, "new.txt"))


def test_undo_discard_puts_back_what_it_threw_away(repo):
    snap(repo, "a")
    write(repo.root, "new.txt", "x")
    write(repo.root, "Song.als", "edited")
    changed = sorted(c.path for c in repo.status())
    repo.discard_changes(repo.status())
    assert_clean(repo)
    repo.undo_discard()
    assert sorted(c.path for c in repo.status()) == changed
    assert read(repo.root, "new.txt") == "x" and read(repo.root, "Song.als") == "edited"
    with pytest.raises(R3VError, match="no discard to take back"):
        repo.undo_discard()


def test_undo_discard_brings_a_deleted_file_back_to_deleted(repo):
    snap(repo, "a")
    os.remove(os.path.join(repo.root, "Song.als"))
    repo.discard_changes(repo.status())
    assert os.path.exists(os.path.join(repo.root, "Song.als"))
    repo.undo_discard()
    assert not os.path.exists(os.path.join(repo.root, "Song.als"))


def test_undo_discard_refuses_when_changed_again_or_moved_on(repo):
    snap(repo, "a")
    write(repo.root, "new.txt", "x")
    repo.discard_changes(repo.status())
    write(repo.root, "new.txt", "y")
    with pytest.raises(R3VError, match="new.txt changed again"):
        repo.undo_discard()
    repo.undo_discard(force=True)
    assert read(repo.root, "new.txt") == "x"
    repo.discard_changes(repo.status())
    write(repo.root, "other.txt", "z")
    snap(repo, "b")
    with pytest.raises(R3VError, match="another version or branch"):
        repo.undo_discard()


def test_discard_without_keep_leaves_the_last_undo(repo):
    snap(repo, "a")
    write(repo.root, "new.txt", "x")
    repo.discard_changes(repo.status())
    write(repo.root, "Song.als", "resaved")
    repo.discard_changes(repo.status(), keep=False)
    repo.undo_discard()
    assert read(repo.root, "new.txt") == "x"


def test_go_reads_and_writes_same_layout(repo):
    """What R3V finds where: HEAD, snapshots, trees, objects, index.bin."""
    m = snap(repo, "a")
    d = repo.dir
    assert open(os.path.join(d, "HEAD")).read() == m.id + "\n"
    assert os.path.exists(os.path.join(d, "snapshots", m.id + ".json"))
    assert os.path.exists(os.path.join(d, "trees", m.tree[:2], m.tree[2:]))
    assert all(repo.store.has(f.hash) for f in m.files)
    assert open(os.path.join(d, "index.bin"), "rb").read().startswith(b"R3V-INDEX-1\n")


def test_set_details_skip_unreadable_sets_but_not_bugs(repo, monkeypatch):
    from dawcommit.project import status as repomod

    m = repo.snapshot("one")
    old = m.file_map()["Song.als"].hash
    with open(repo.abs("Song.als"), "wb") as f:
        f.write(b"half-written by Live")  # (not gzip yet)
    assert repo.working_set_diff(old, "", "Song.als") is None
    assert repo.stored_set_diff(old, "ab" * 32) is None  # (not stored here)

    def bug(a, b):
        raise TypeError("a bug in the diff")

    monkeypatch.setattr(repomod, "set_diff", bug)
    with pytest.raises(TypeError):
        repo.stored_set_diff(old, old)


def test_macos_hidden_files_are_left_out(new_project):
    """On an exFAT drive macOS writes "._<name>" beside every file. Saving a
    version must leave them out, and never read "._Song.als" as a set."""
    from dawcommit.project.repo import is_set

    root = new_project()
    write(root, "._Song.als", b"\x00\x05\x16\x07 Mac OS X")  # an AppleDouble header, not gzip
    write(root, "Samples/._kick.wav", b"\x00\x05\x16\x07")
    write(root, ".DS_Store", b"x")
    r = Repo.init(root)
    m = snap(r, "first")
    paths = {f.path for f in m.files or []}
    assert "Song.als" in paths
    assert not any(p.rsplit("/", 1)[-1].startswith("._") or p.endswith(".DS_Store") for p in paths)
    assert is_set("Song.als") and is_set("a/B.ALS")
    assert not is_set("._Song.als") and not is_set("a/._B.als")


def test_macos_hidden_files_inside_r3v_are_skipped(new_project):
    """On exFAT macOS writes "._<name>" beside .r3v's own files too: a
    branch named "._main" or a version "._<id>.json" mustn't appear."""
    root = new_project()
    r = Repo.init(root)
    m = snap(r, "first")
    junk = b"\x00\x05\x16\x07\x00\x02\x00\x00Mac OS X        \xb0\xff"
    for rel in (".r3v/branches/._main", f".r3v/snapshots/._{m.id}.json", ".r3v/._HEAD", ".r3v/branches/.DS_Store"):
        write(root, rel, junk)
    r = Repo.open(root)
    assert set(r.branch_heads()) == {"main"}
    assert r.stored_versions() == [m.id]
    assert [v.id for v in r.log()] == [m.id]
    r.tags()  # (reads every branch's head: the error a real exFAT project hit)


def test_names_a_drive_would_merge_are_refused_before_writing(new_project, tmp_path, monkeypatch):
    """A version saved on a case-sensitive drive can hold Kick.wav and
    kick.wav. Written where they're one name, one would be lost without a
    word: the version is refused before anything is written."""
    import copy

    from dawcommit.project import NamesCollide
    from dawcommit.project import checkout as co
    from dawcommit.project.repo import colliding_names
    from dawcommit.store.manifest import FileEntry

    root = new_project()
    r = Repo.init(root)
    first = snap(r, "first")
    m = copy.deepcopy(r.load(first.id))
    some = (m.files or [])[0]
    m.files = [*(m.files or []), FileEntry("Samples/Kick.wav", some.hash, some.size),
               FileEntry("Samples/kick.wav", some.hash, some.size)]
    m.parents, m.message = [first.id], "two kicks"
    r.save(m)
    monkeypatch.setattr(co, "folds_names", lambda folder: True)
    with pytest.raises(NamesCollide, match="Kick.wav and Samples/kick.wav"):
        r.export(m.id, str(tmp_path / "copy"))
    assert not (tmp_path / "copy").exists()
    with pytest.raises(NamesCollide):
        r.checkout(m.id, True)
    assert not os.path.exists(os.path.join(root, "Samples", "kick.wav"))
    # On a case-sensitive drive both are fine; an accent written two ways never is.
    assert colliding_names(["Kick.wav", "kick.wav"], False) == []
    assert colliding_names(["Caf\u00e9.wav", "Cafe\u0301.wav"], False) == [("Caf\u00e9.wav", "Cafe\u0301.wav")]


def test_this_drive_folds_names(tmp_path):
    from dawcommit.project.repo import folds_names

    assert isinstance(folds_names(str(tmp_path)), bool)
    assert not [n for n in os.listdir(tmp_path) if n.startswith(".r3v-case-")]  # (the probe is gone)


def test_quick_changes_reads_no_file(new_project, monkeypatch):
    """The song list's count of changes comes from sizes and times: no file
    is read, so a big song in a synced folder lists at once."""
    import dawcommit.project.repo as repomod

    root = new_project()
    r = Repo.init(root)
    files = len(r.scan())
    read = []
    real = repomod.hash_file
    monkeypatch.setattr(repomod, "hash_file", lambda p: read.append(p) or real(p))
    assert r.quick_changes() == files and read == []  # (no version yet: every file is new)
    monkeypatch.setattr(repomod, "hash_file", real)
    snap(r, "first")
    old = os.stat(os.path.join(root, "Song.als")).st_mtime_ns - 10_000_000_000
    for d, _, fs in os.walk(root):
        if ".r3v" not in d:
            for f in fs:
                os.utime(os.path.join(d, f), ns=(old, old))  # (older than the index's time window)
    Repo.open(root).status()  # (the index notes the new times)
    monkeypatch.setattr(repomod, "hash_file", lambda p: read.append(p) or real(p))
    r = Repo.open(root)
    assert r.quick_changes() == 0
    write(root, "notes.txt", "new")
    assert r.quick_changes() == 1
    os.remove(os.path.join(root, "Song.als"))
    assert r.quick_changes() == 2 and read == []
