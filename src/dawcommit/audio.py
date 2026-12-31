"""Audio files for the window to play: AIFF turned into WAV, since the web
views the window runs in play WAV, MP3, FLAC and OGG but not AIFF.

Ported from R3V internal/audio (aiff.go). R3V's peaks.go (a waveform worked
out by the engine) isn't ported: the window draws the waveform from the
audio it already has.
"""

from __future__ import annotations

import math
import struct

KINDS = {".wav": "audio/wav", ".wave": "audio/wav", ".aif": "audio/aiff", ".aiff": "audio/aiff", ".aifc": "audio/aiff",
         ".mp3": "audio/mpeg", ".flac": "audio/flac", ".ogg": "audio/ogg", ".m4a": "audio/mp4"}


MAX_BYTES = 400 << 20  # (a 20-minute 24-bit stereo bounce fits; the window holds it whole)


class AudioError(ValueError):
    """A file that can't be turned into something the window plays."""


def kind_of(path: str) -> str:
    """The audio type a file's name says ("" when it isn't audio)."""
    dot = path.rfind(".")
    return KINDS.get(path[dot:].lower(), "") if dot >= 0 else ""


def is_aiff(data: bytes) -> bool:
    """Whether data starts like an AIFF or AIFF-C file."""
    return len(data) >= 12 and data[:4] == b"FORM" and data[8:12] in (b"AIFF", b"AIFC")


def _extended(b: bytes) -> float:
    """An 80-bit IEEE 754 extended float (AIFF sample rates)."""
    exp = struct.unpack(">H", b[0:2])[0] & 0x7FFF
    mant = struct.unpack(">Q", b[2:10])[0]
    if exp == 0 and mant == 0:
        return 0.0
    v = mant * math.pow(2, exp - 16383 - 63)
    return -v if b[0] & 0x80 else v


def aiff_to_wav(data: bytes) -> bytes:
    """Turns uncompressed AIFF / AIFF-C ("NONE", "twos", "sowt", "fl32", "fl64") into a WAV file.

    Raises:
        AudioError: It isn't AIFF, or is compressed in a way not handled.
    """
    if not is_aiff(data):
        raise AudioError("not an AIFF file")
    channels = bits = 0
    rate = 0.0
    compression = b"NONE"
    sound: bytes | None = None
    have_comm = False
    p = 12
    while p + 8 <= len(data):
        cid = data[p:p + 4]
        size = struct.unpack(">I", data[p + 4:p + 8])[0]
        body = data[p + 8:p + 8 + size]  # (a truncated file: what's there)
        size = len(body) if size > len(body) else size
        if cid == b"COMM":
            if len(body) < 18:
                raise AudioError("AIFF: short COMM chunk")
            channels = struct.unpack(">H", body[0:2])[0]
            bits = struct.unpack(">H", body[6:8])[0]
            rate = _extended(body[8:18])
            if data[8:12] == b"AIFC" and len(body) >= 22:
                compression = body[18:22]
            have_comm = True
        elif cid == b"SSND":
            if len(body) < 8:
                raise AudioError("AIFF: short SSND chunk")
            offset = struct.unpack(">I", body[0:4])[0]
            if 8 + offset > len(body):
                raise AudioError("AIFF: bad SSND offset")
            sound = body[8 + offset:]
        p += 8 + size + size % 2  # (chunks are padded to an even length)
    if not have_comm or sound is None:
        raise AudioError("AIFF: missing COMM or SSND chunk")
    if channels < 1 or rate <= 0:
        raise AudioError("AIFF: bad format")
    fmt, big = 1, True
    if compression in (b"NONE", b"twos"):
        pass
    elif compression == b"sowt":
        big = False
    elif compression in (b"fl32", b"FL32"):
        fmt, bits = 3, 32
    elif compression in (b"fl64", b"FL64"):
        fmt, bits = 3, 64
    else:
        raise AudioError(f"AIFF-C compression {compression.decode('latin-1')!r} is not supported")
    if bits < 8 or bits > 64:
        raise AudioError(f"AIFF: {bits}-bit samples are not supported")
    per = (bits + 7) // 8
    frame = per * channels
    sound = sound[:len(sound) - len(sound) % frame]
    if per == 1:
        pcm = bytes((b + 128) & 0xFF for b in sound)  # (AIFF 8-bit is signed, WAV 8-bit unsigned)
    elif big:
        import numpy as np

        pcm = np.frombuffer(sound, dtype=np.uint8).reshape(-1, per)[:, ::-1].tobytes()
    else:
        pcm = bytes(sound)
    hz = round(rate)
    return (b"RIFF" + struct.pack("<I", 36 + len(pcm)) + b"WAVEfmt " +
            struct.pack("<IHHIIHH", 16, fmt, channels, hz, hz * frame, frame, per * 8) +
            b"data" + struct.pack("<I", len(pcm)) + pcm)
