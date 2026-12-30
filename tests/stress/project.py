"""A small project in a known state, for the stress tests, and the checks
that nothing in it was lost."""

from __future__ import annotations

import io
import json
import os
import shutil

from dawcommit.cli import main as climain

from ..conftest import LIVE, read, write

UNSAVED = "an idea not saved as a version yet"


def dcm(folder: str, *args: str) -> tuple[int, dict]:
    """Runs dcm on the project, in this process; its exit status and JSON."""
    out, err = io.StringIO(), io.StringIO()
    code = climain.main(["-C", folder, *args, "--json"], stdout=out, stderr=err)
    text = out.getvalue().strip()
    return code, json.loads(text) if text else {}


def must(folder: str, *args: str) -> dict:
    code, r = dcm(folder, *args)
    assert code == 0, (args, r)
    return r


def make(root: str) -> str:
    """A project with two versions on main, a branch "idea" with one of its
    own, and on main a change not saved as a version (notes.txt)."""
    p = os.path.join(root, "Song Project")
    os.makedirs(p)
    shutil.copy(LIVE / "SampleAbletonProject_v2.als", os.path.join(p, "Song.als"))
    shutil.copytree(LIVE / "Samples", os.path.join(p, "Samples"))
    shutil.copytree(LIVE / "Ableton Project Info", os.path.join(p, "Ableton Project Info"))
    write(p, "notes.txt", "first notes")
    must(p, "init")
    must(p, "commit", "-m", "First version")
    write(p, "lyrics.txt", "verse one")
    must(p, "commit", "-m", "Lyrics")
    must(p, "branch", "new", "idea")
    write(p, "lyrics.txt", "verse one, sung higher")
    shutil.copy(LIVE / "SampleAbletonProject_v3.als", os.path.join(p, "Song.als"))
    must(p, "commit", "-m", "Higher")
    must(p, "switch", "main")
    write(p, "notes.txt", UNSAVED)
    return p


def copy(template: str, root: str) -> str:
    """A fresh copy of a project made by make()."""
    dst = os.path.join(root, os.path.basename(template))
    shutil.copytree(template, dst, symlinks=True)
    return dst


def check_sound(p: str) -> dict:
    """The project opens, its store checks out, and nothing is left half-way.

    Returns:
        Its status (after any stopped switch was put right).
    """
    code, r = dcm(p, "verify")
    assert code == 0 and r["result"]["open_problems"] == 0, r
    code, st = dcm(p, "status")
    assert code == 0, st
    assert "unfinished" not in json.dumps(st), st  # (files changed after a switch stopped: none did)
    return st["result"]


def unsaved_kept(p: str) -> None:
    """The change not saved as a version is still somewhere: in the files,
    parked on main, or in the last discard (Undo)."""
    if os.path.exists(os.path.join(p, "notes.txt")) and read(p, "notes.txt") == UNSAVED:
        return
    st = check_sound(p)
    if st.get("branch") != "main":
        must(p, "switch", "main")
    if read(p, "notes.txt") == UNSAVED:
        return
    code, r = dcm(p, "discard", "--undo")
    assert code == 0, f"the unsaved change is lost: {r}"
    assert read(p, "notes.txt") == UNSAVED


def link_notion(p: str) -> str:
    """Links the project to a (made-up) Notion page: changes are queued to
    go, and nothing is sent (no sync runs in tests)."""
    import json

    d = {"song": "00000000-0000-4000-8000-000000000001", "title": "SONG", "workspace": "w", "profile": "Music Projects",
         "songs": "00000000-0000-4000-8000-000000000002", "tasks": "00000000-0000-4000-8000-000000000003",
         "comments": True, "milestones": False}
    with open(os.path.join(p, ".r3v", "notion.json"), "w") as f:
        json.dump(d, f)
    return p


def notion_queue(p: str) -> list:
    """What's queued for Notion: always readable JSON (a list), or nothing."""
    import json

    path = os.path.join(p, ".r3v", "notion-queue.json")
    if not os.path.exists(path):
        return []
    with open(path) as f:
        q = json.load(f)
    assert isinstance(q, list), q
    return q


def listed_with_labels(p: str) -> None:
    """For renaming a milestone or a stage: the song on the app's list (a
    settings folder of its own), its latest version tagged Master and a
    Mixing task."""
    cfg = os.path.join(os.path.dirname(p), "settings")
    os.makedirs(cfg, exist_ok=True)
    os.environ["DCM_CONFIG_DIR"] = cfg  # (put back by the test's monkeypatch fixture)
    from dawcommit.server import registry

    registry.add(p)
    must(p, "tag", "HEAD", "Master")
    must(p, "task", "--stage", "Mixing", "add", "kick")


def renamed_or_not(p: str, action: str, list_kept: bool = False, done: bool = False) -> None:
    """After a rename stopped part-way: the song has the old name or the new
    one (never half, never lost), and if the list has the new name, so does
    the song. Unless done, renaming again (when the list still has the old
    name) finishes it."""
    kind, old, new = ("milestones", "Master", "Final") if action == "rename-milestone" else ("stages", "Mixing", "Mix down")
    names = [x["name"] for x in must(p, kind)["result"][kind]]
    if kind == "milestones":
        got = must(p, "note", "HEAD")["result"].get("tags", [])
        assert got in ([old], [new]) if not done else got == [new], got
    else:
        got = [t.get("stage") for t in must(p, "task")["result"]["tasks"]]
        assert got in ([old], [new]) if not done else got == [new], got
    assert (old in names) != (new in names), names
    if list_kept:
        assert old in names, names
    if new in names:
        assert got == [new], got
    elif not done:
        must(p, kind, "rename", old, new)
        renamed_or_not(p, action, done=True)
