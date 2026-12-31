"""The engine the browser tests (ui/e2e, Playwright) talk to: a demo song,
then ``dcm serve`` on 127.0.0.1, all in a scratch folder.

    uv run python -m tests.e2e.serve DIR PORT

DIR gets ``config/`` (DCM_CONFIG_DIR: engine.json with the token, settings,
the song list) and ``template/Song Project``, which each test copies to a
folder of its own. Nothing outside DIR is read or written, and Live looks
closed whatever is open (DCM_FAKE_LIVE=closed), so switching never waits
for Live.

The song: Song.als (Live's sample set) and its samples, saved as
  1. "First version"
  2. "First bounce": Bounces/Mix v1.wav (a 2-second tone)
  3. "Vital, brighter": the track Vital renamed, Bounces/Mix v2.aif
  4. "Lyrics": lyrics.txt
then a branch idea/slower with a version of its own ("Slower"), back on
main with notes.txt changed and not saved (and Song.als as saved: see unrelink), a milestone (Demo) on version 2,
a tag (rough) on version 3 and two tasks.
"""

from __future__ import annotations

import io
import json
import math
import os
import shutil
import struct
import sys
import wave
from pathlib import Path

LIVE = Path(__file__).resolve().parents[2] / "upstream" / "r3v" / "testdata" / "live"
RATE = 44100


def tone(seconds: float, hz: float) -> list[int]:
    """A sine tone, as 16-bit samples (mono)."""
    return [int(12000 * math.sin(2 * math.pi * hz * i / RATE)) for i in range(int(seconds * RATE))]


def write_wav(path: str, samples: list[int]) -> None:
    with wave.open(path, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(RATE)
        w.writeframes(b"".join(struct.pack("<h", s) for s in samples))


def write_aiff(path: str, samples: list[int]) -> None:
    """A 16-bit mono AIFF at 44.1 kHz (big endian)."""
    comm = struct.pack(">HIH", 1, len(samples), 16) + bytes([0x40, 0x0E, 0xAC, 0x44]) + bytes(6)
    ssnd = struct.pack(">II", 0, 0) + b"".join(struct.pack(">h", s) for s in samples)
    body = b"AIFF" + b"COMM" + struct.pack(">I", len(comm)) + comm + b"SSND" + struct.pack(">I", len(ssnd)) + ssnd
    with open(path, "wb") as f:
        f.write(b"FORM" + struct.pack(">I", len(body)) + body)


def dcm(folder: str, *args: str) -> dict:
    """Runs dcm on the song, in this process; stops on a failure."""
    from dawcommit.cli import main as climain

    out, err = io.StringIO(), io.StringIO()
    code = climain.main(["-C", folder, *args, "--json"], stdout=out, stderr=err)
    if code != 0:
        raise SystemExit(f"dcm {' '.join(args)} failed: {out.getvalue()} {err.getvalue()}")
    return json.loads(out.getvalue() or "{}")


def write(folder: str, name: str, text: str) -> None:
    with open(os.path.join(folder, name), "w", encoding="utf-8") as f:
        f.write(text)


def rename_track(set_path: str, tid: str, name: str) -> None:
    from dawcommit.als.als import LiveSet

    s = LiveSet.load(set_path)
    t = s.track_by_id()[tid]
    t.elem.need("Name/UserName").set("Value", name)
    t.elem.need("Name/EffectiveName").set("Value", name)
    s.save(set_path)


def unrelink(folder: str, rel: str) -> None:
    """Puts back the set's bytes as saved in the version the song is on.

    A switch rewrites a set's sample paths for this computer (relinking,
    as R3V does), and only the index (by the file's size and time) maps
    the rewritten file back to the version. Each test copies this song,
    which changes those times, so the copy would show the set as changed
    with no changes in it. Saved bytes copy cleanly."""
    from dawcommit.project import Repo

    r = Repo.open(folder)
    r.export_object(r.load(r.head()).file_map()[rel].hash, os.path.join(folder, rel))
    dcm(folder, "status")  # (the index learns the file again)


def make_song(root: str) -> str:
    """The demo song (see the module's docstring); its folder."""
    p = os.path.join(root, "Song Project")
    shutil.rmtree(p, ignore_errors=True)
    os.makedirs(os.path.join(p, "Bounces"))
    shutil.copy(LIVE / "SampleAbletonProject_v2.als", os.path.join(p, "Song.als"))
    shutil.copytree(LIVE / "Samples", os.path.join(p, "Samples"))
    shutil.copytree(LIVE / "Ableton Project Info", os.path.join(p, "Ableton Project Info"))
    write(p, "notes.txt", "first notes")
    dcm(p, "init")
    dcm(p, "commit", "-m", "First version")
    write_wav(os.path.join(p, "Bounces", "Mix v1.wav"), tone(2, 220))
    dcm(p, "commit", "-m", "First bounce")
    rename_track(os.path.join(p, "Song.als"), "13", "Vital, brighter")
    write_aiff(os.path.join(p, "Bounces", "Mix v2.aif"), tone(2, 330))
    dcm(p, "commit", "-m", "Vital, brighter")
    write(p, "lyrics.txt", "verse one")
    dcm(p, "commit", "-m", "Lyrics")
    dcm(p, "branch", "new", "idea/slower")
    write(p, "lyrics.txt", "verse one, slower")
    dcm(p, "commit", "-m", "Slower")
    dcm(p, "switch", "main")
    unrelink(p, "Song.als")
    versions = [v["id"] if "id" in v else v["version"] for v in dcm(p, "log")["result"]["versions"]]
    dcm(p, "tag", versions[-2], "Demo")  # (a milestone, from the list; newest first: version 2)
    dcm(p, "tag", versions[1], "rough")  # (a tag: version 3)
    dcm(p, "task", "add", "Record the vocal")
    dcm(p, "task", "add", "Fix the hi-hats")
    write(p, "notes.txt", "an idea not saved as a version yet")
    return p


def main(argv: list[str]) -> None:
    folder, port = os.path.abspath(argv[0]), int(argv[1])
    os.makedirs(folder, exist_ok=True)
    os.environ["DCM_CONFIG_DIR"] = os.path.join(folder, "config")
    os.environ["R3V_AUTHOR"] = "Sam"
    os.environ["DCM_FAKE_LIVE"] = "closed"
    make_song(os.path.join(folder, "template"))
    from dawcommit.cli import main as climain

    sys.exit(climain.main(["serve", "--port", str(port)]))


if __name__ == "__main__":
    main(sys.argv[1:])
