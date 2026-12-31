"""Finding the song Live has open from Live's log (platform/livelog.py)."""

from __future__ import annotations

import os

from dawcommit.platform import livelog


def song(tmp_path, name: str, folder: str = "", info: bool = True) -> str:
    """A set on disk: <tmp>/<name> Project/<folder>/<name>.als."""
    project = tmp_path / f"{name} Project"
    d = project / folder if folder else project
    d.mkdir(parents=True, exist_ok=True)
    if info:
        (project / "Ableton Project Info").mkdir(exist_ok=True)
    p = d / f"{name}.als"
    p.write_bytes(b"x")
    return str(p)


def line(path: str, t: str = "2026-12-31T10:00:00.000001") -> str:
    return f'{t}: info: Loading document "{path}"\n'


def test_the_newest_set_of_that_name_still_there(tmp_path):
    old = song(tmp_path / "old", "Night Bus")
    new = song(tmp_path / "new", "Night Bus")
    gone = str(tmp_path / "gone" / "Night Bus.als")
    text = line(old) + line("/Applications/Ableton Live 12 Suite.app/Contents/App-Resources/Builtin/Templates/DefaultLiveSet.als") \
        + line(new) + line(gone)
    got = livelog.find("Night Bus", text)
    assert got == {"set": new, "project": os.path.dirname(new)}
    assert livelog.find("night bus", text) == got  # (Live's title and the file's name can differ in case)
    assert livelog.find("Other", text) is None


def test_a_set_in_a_subfolder_belongs_to_its_project(tmp_path):
    p = song(tmp_path, "PIGLETT_mix_v1", folder="VERSIONS")
    got = livelog.find("PIGLETT_mix_v1", line(p))
    assert got and got["project"] == str(tmp_path / "PIGLETT_mix_v1 Project")
    bare = song(tmp_path / "loose", "Sketch", info=False)
    assert livelog.find("Sketch", line(bare))["project"] == os.path.dirname(bare)


def test_windows_paths_and_other_lines(tmp_path):
    p = song(tmp_path, "Beat")
    text = "noise\n    file:///x/Beat%20x.als\n" + line(p).replace("info:", "info:") + "2026: info: Default App: TryToLoadTemplate\n"
    assert livelog.loaded_sets(text) == [p]
    assert livelog.loaded_sets(line(r"C:\Users\sam\Music\Beat Project\Beat.als")) == [r"C:\Users\sam\Music\Beat Project\Beat.als"]


def test_untitled_and_templates_are_never_found(tmp_path):
    t = song(tmp_path, "DefaultLiveSet")
    assert livelog.find("Untitled", line(t)) is None
    assert livelog.find("DefaultLiveSet", line(t)) is None
    assert livelog.find("", line(t)) is None


def test_only_the_end_of_a_big_log_is_read(tmp_path):
    p = song(tmp_path, "Late")
    log = tmp_path / "Log.txt"
    with open(log, "w", encoding="utf-8") as f:
        f.write(line(str(tmp_path / "x.als")) * 20000)
        f.write(line(p))
    text = livelog.tail(str(log), limit=4096)
    assert len(text.encode()) <= 4096
    assert text.splitlines()[0].startswith("2026")  # (a line cut in two at the start is dropped)
    assert livelog.loaded_sets(text)[-1] == p


def test_a_missing_or_unreadable_log_means_not_found(tmp_path, monkeypatch):
    assert livelog.tail(str(tmp_path / "nope.txt")) == ""
    assert livelog.newest_log([str(tmp_path / "a"), str(tmp_path / "b")]) == ""
    monkeypatch.setattr(livelog, "newest_log", lambda dirs=None: "")
    assert livelog.find("Song") is None
    assert livelog.status() == "not found"


def test_the_newest_log_is_the_running_lives(tmp_path):
    for i, v in enumerate(["Live 12.3", "Live 12.4.17"]):
        d = tmp_path / v
        d.mkdir()
        (d / "Log.txt").write_text("x")
        os.utime(d / "Log.txt", (1000 + i, 1000 + i))
    assert livelog.newest_log([str(tmp_path / "Live 12.3"), str(tmp_path / "Live 12.4.17")]) == str(tmp_path / "Live 12.4.17" / "Log.txt")
