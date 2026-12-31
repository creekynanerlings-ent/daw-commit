"""What changed in each file, in plain words (project/details.py)."""

from __future__ import annotations

import io
import os
import shutil
import struct
import wave

import pytest

from dawcommit.project.details import audio_info, for_repo, size_text

from ...conftest import UPSTREAM, write

LIVE = UPSTREAM / "testdata" / "live"


def wav(path: str, seconds: float, rate: int = 44100, channels: int = 2, fill: bytes = b"\0\0") -> None:
    os.makedirs(os.path.dirname(path), exist_ok=True)
    with wave.open(path, "wb") as w:
        w.setnchannels(channels)
        w.setsampwidth(2)
        w.setframerate(rate)
        w.writeframes(fill * channels * int(rate * seconds))


def aiff_header(frames: int, rate: int, channels: int) -> bytes:
    """An AIFF file's start: FORM, then COMM with an 80-bit sample rate."""
    exp = 16383 + rate.bit_length() - 1
    mant = rate << (64 - rate.bit_length())
    comm = struct.pack(">HIH", channels, frames, 16) + struct.pack(">H", exp) + mant.to_bytes(8, "big")
    body = b"AIFF" + b"COMM" + struct.pack(">I", len(comm)) + comm
    return b"FORM" + struct.pack(">I", len(body)) + body


def flac_header(total: int, rate: int, channels: int) -> bytes:
    bits = (rate << 44) | ((channels - 1) << 41) | (15 << 36) | total
    info = bytes(10) + bits.to_bytes(8, "big") + bytes(16)
    return b"fLaC" + bytes([0x80, 0, 0, 34]) + info


def test_sample_headers():
    b = io.BytesIO()
    with wave.open(b, "wb") as w:
        w.setnchannels(1)
        w.setsampwidth(2)
        w.setframerate(48000)
        w.writeframes(b"\0\0" * 96000)
    b.seek(0)
    assert audio_info(b) == {"seconds": 2.0, "rate": 48000, "channels": 1}
    got = audio_info(io.BytesIO(aiff_header(44100 * 3, 44100, 2)))
    assert got is not None and round(got["seconds"], 3) == 3.0 and got["rate"] == 44100 and got["channels"] == 2
    assert audio_info(io.BytesIO(flac_header(96000 * 4, 96000, 2))) == {"seconds": 4.0, "rate": 96000, "channels": 2}
    assert audio_info(io.BytesIO(b"ID3 not a header we read")) is None
    assert audio_info(io.BytesIO(b"")) is None


def test_sizes():
    assert size_text(512) == "512 bytes"
    assert size_text(740_000) == "740 KB"
    assert size_text(3_700_000_000) == "3.7 GB"


@pytest.fixture
def song(repo):
    """A repo with a set that plays a sample, a sample, lyrics and a picture."""
    if not LIVE.exists():
        pytest.skip("upstream/r3v submodule not checked out")
    shutil.copy(LIVE / "Split-A.als", os.path.join(repo.root, "Song.als"))
    wav(os.path.join(repo.root, "Samples/Recorded/Take.wav"), 3)
    write(repo.root, "lyrics.txt", "verse\nchorus\n")
    write(repo.root, "cover.png", "x" * 100)
    repo.snapshot("first")
    return repo


def now(repo):
    changes = repo.status(read_only=True)
    head = repo.load(repo.head()).file_map()
    return for_repo(repo, changes, head)


def test_every_kind_of_file_says_what_changed(song):
    wav(os.path.join(song.root, "Samples/Recorded/Take.wav"), 5, rate=48000, channels=1)
    write(song.root, "lyrics.txt", "verse\nverse two\nchorus\n")
    write(song.root, "cover.png", "y" * 300)
    write(song.root, "notes.md", "try a key change")
    d = now(song)
    take = d["Samples/Recorded/Take.wav"]
    assert take["summary"] == "5.00 s, was 3.00 s · 48 kHz mono, was 44.1 kHz stereo · 480 KB, was 529 KB"
    assert take["lines"][-1] == "No Live Set uses it"
    assert d["lyrics.txt"] == {"summary": "1 line added", "lines": ["+ verse two"]}
    assert d["cover.png"]["summary"] == "Picture · 300 bytes, was 100 bytes"
    assert d["notes.md"]["summary"] == "1 line added"
    for v in d.values():
        assert v["summary"] and v["summary"] != "Changed"


def test_a_sample_edited_in_place_says_its_sound_changed(song):
    wav(os.path.join(song.root, "Samples/Recorded/Take.wav"), 3, fill=b"\1\0")
    take = now(song)["Samples/Recorded/Take.wav"]
    assert take["summary"].endswith("same length and size: the sound inside changed")


def test_a_removed_sample_and_a_moved_one(song):
    os.makedirs(os.path.join(song.root, "Samples/Kept"))
    os.rename(os.path.join(song.root, "Samples/Recorded/Take.wav"), os.path.join(song.root, "Samples/Kept/Take.wav"))
    d = now(song)
    moved = d["Samples/Kept/Take.wav"]
    assert moved["summary"] == "Moved from Samples/Recorded/ to Samples/Kept/"
    os.remove(os.path.join(song.root, "Samples/Kept/Take.wav"))
    gone = now(song)["Samples/Recorded/Take.wav"]
    assert gone["summary"].startswith("Removed · was 3.00 s")
    assert gone["lines"][1] == "No Live Set used it"


def test_a_set_whose_only_change_is_lives_view():
    from dawcommit.diff.diff import SetDiff
    from dawcommit.project.details import set_details
    from dawcommit.project.repo import Change

    c = Change("Song.als", "modified")
    c.explained = SetDiff()
    assert set_details(c)["summary"] == "Only Live's view changed (zoom, scroll, what's selected): the music is the same"


def test_a_changed_set_has_its_exact_lines_and_a_summary(song):
    shutil.copy(LIVE / "Split-B.als", os.path.join(song.root, "Song.als"))
    d = now(song)["Song.als"]
    assert d["summary"] and "set" in d
    assert any(l.startswith("~ AudioTrack") for l in d["set"])


def test_two_versions(song):
    a = song.load(song.head())
    shutil.copy(LIVE / "Split-B.als", os.path.join(song.root, "Song.als"))
    write(song.root, "lyrics.txt", "chorus\n")
    b = song.snapshot("second")
    from dawcommit.project.merging import file_changes

    d = for_repo(song, file_changes(a, b), a.file_map(), b.file_map())
    assert d["lyrics.txt"]["summary"] == "1 line removed"
    assert any(l.startswith("~ AudioTrack") for l in d["Song.als"]["set"])
