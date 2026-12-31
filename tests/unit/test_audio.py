"""AIFF turned into WAV for the window to play (audio.py; R3V's aiff_test.go)."""

from __future__ import annotations

import math
import struct

import pytest

from dawcommit.audio import AudioError, _extended, aiff_to_wav, kind_of


def aiff(samples: list[int], sowt: bool = False) -> bytes:
    """A small AIFF file: 16-bit stereo at 44.1 kHz, big endian (or AIFF-C sowt, little endian)."""
    comm = struct.pack(">HIH", 2, len(samples) // 2, 16) + bytes([0x40, 0x0E, 0xAC, 0x44]) + bytes(6)
    if sowt:
        comm += b"sowt"
    ssnd = struct.pack(">II", 0, 0) + b"".join(struct.pack("<h" if sowt else ">h", s) for s in samples)
    body = (b"AIFC" if sowt else b"AIFF") + b"COMM" + struct.pack(">I", len(comm)) + comm + b"SSND" + struct.pack(">I", len(ssnd)) + ssnd
    return b"FORM" + struct.pack(">I", len(body)) + body


@pytest.mark.parametrize("sowt", [False, True])
def test_aiff_to_wav(sowt):
    samples = [1, -2, 300, -32768]
    wav = aiff_to_wav(aiff(samples, sowt))
    assert wav[:4] == b"RIFF" and wav[8:16] == b"WAVEfmt "
    ch, rate = struct.unpack("<HI", wav[22:28])
    assert (ch, rate, struct.unpack("<H", wav[34:36])[0]) == (2, 44100, 16)
    assert list(struct.unpack("<4h", wav[44:52])) == samples
    with pytest.raises(AudioError):
        aiff_to_wav(b"RIFF....WAVE")


def test_extended():
    for rate in (44100, 48000, 96000, 22050):
        exp = math.floor(math.log2(rate))
        mant = int(rate * 2 ** (63 - exp))
        assert _extended(struct.pack(">HQ", exp + 16383, mant)) == rate


def test_kinds():
    assert kind_of("Bounces/Mix v3.WAV") == "audio/wav"
    assert kind_of("x.aif") == "audio/aiff" and kind_of("lyrics.txt") == "" and kind_of("noext") == ""
