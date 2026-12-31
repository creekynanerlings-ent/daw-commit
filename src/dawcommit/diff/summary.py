"""A version's changes in one plain-English line, for musicians.

Built from the same set diffs ``dcm show`` lists, biggest first:
"Tempo 120 → 124 BPM, Bass down 14 dB, new track “Vocal chop”". At most
MAX_PARTS parts are named; the rest are counted ("and 3 more changes").
A plugin re-saving its own state (noise) is left out. What a newer Live
changes by itself when it re-saves a set (a whole set-wide part, a device's
unnamed values, a clip's internal elements) is named only after what the
musician changed, however R3V weighs it.
"""

from __future__ import annotations

import re
from dataclasses import dataclass

from .diff import SetDiff, TrackChange
from .weight import _RANK, ARRANGEMENT, MIX, NOISE, SOUND, TIDY, detail_weight

MAX_PARTS = 3

# The set-wide parts R3V compares whole, as Live calls them, and how much
# each says here: only scenes are music; the rest change whole when Live
# re-saves, without saying what (R3V's own weights are kept for dcm diff).
_SECTIONS = {"main": ("main track", TIDY), "transport": ("transport", TIDY), "locators": ("locators", TIDY),
             "scenes": ("scenes", ARRANGEMENT), "grooves": ("groove pool", TIDY),
             "sends_pre": ("send settings", TIDY)}

# The clip parts a musician changes (diff.CLIP_PARTS); any other element
# (AutomationEnvelopesListWrapper, SampleRef...) is Live's own bookkeeping.
_CLIP_PARTS = {"notes", "fades", "loop", "warp markers", "clip envelopes", "name", "color"}

SAMPLE_EXTS = (".wav", ".aif", ".aiff", ".mp3", ".flac", ".ogg", ".m4a")


@dataclass
class _Part:
    text: str
    weight: str


def _num(s: str) -> float | None:
    m = re.search(r"-?\d+(?:\.\d+)?", s)
    return float(m.group()) if m else None


def _plain(n: float) -> str:
    """A number without a needless ".0" (124.0 -> "124", 0.5 -> "0.5")."""
    return f"{n:.1f}".rstrip("0").rstrip(".")


def _volume(name: str, d: str) -> str:
    """ "mixer volume: +0.0 dB -> -14.0 dB" -> "Bass down 14 dB"."""
    a, _, b = d.partition(": ")[2].partition(" -> ")
    va, vb = _num(a), _num(b)
    if va is None or vb is None or "inf" in a or "inf" in b:
        return f"{name} volume changed"
    step = vb - va
    if abs(step) < 0.05:
        return f"{name} volume changed"
    return f"{name} {'up' if step > 0 else 'down'} {_plain(abs(step))} dB"


def device_name(label: str) -> str:
    """A device as a musician knows it: 'DrumGroupDevice "909 Core Kit"' -> "909 Core Kit"."""
    m = re.fullmatch(r'\w+ "(.+)"', label)
    return m.group(1) if m else label


def _track_parts(tc: TrackChange) -> list[_Part]:
    name = tc.name or "a track"
    if tc.status == "added":
        return [_Part(f"new track “{name}”", ARRANGEMENT)]
    if tc.status == "removed":
        return [_Part(f"removed track “{name}”", ARRANGEMENT)]
    parts: list[_Part] = []
    clips = {"+": 0, "-": 0, "~": 0}
    resaved_clips = 0  # changed only in Live's own elements
    devices_changed: list[str] = []
    devices_resaved: list[str] = []  # only unnamed values changed
    devices_newer: dict[str, str] = {}  # only settings a newer Live added: the Live
    for d in tc.details:
        w = detail_weight(d)
        if w == NOISE:
            continue
        if d.startswith("mixer volume:"):
            parts.append(_Part(_volume(name, d), MIX))
        elif d.startswith("mixer pan"):
            parts.append(_Part(f"{name} panned", MIX))
        elif d.startswith(("mixer ", "sends:", "routing ")):
            parts.append(_Part(f"{name} mix changed", MIX))
        elif d.startswith(("+ automation ", "- automation ", "~ automation ")):
            parts.append(_Part(f"{name} automation changed", MIX))
        elif d.startswith("+ device "):
            parts.append(_Part(f"{device_name(d[len('+ device '):])} on {name}", SOUND))
        elif d.startswith("- device "):
            parts.append(_Part(f"{device_name(d[len('- device '):])} off {name}", SOUND))
        elif d.startswith("~ device "):
            dev = device_name(d[len("~ device "):].partition(": ")[0])
            newer = re.search(r": new settings from Live (\S+), at their defaults$", d)
            if newer:
                devices_newer.setdefault(dev, newer.group(1))
                continue
            into = devices_resaved if d.endswith(" internal value(s) changed") else devices_changed
            if dev not in into:
                into.append(dev)
        elif d.startswith("~ clip ") and w != TIDY and not _musical_clip_change(d):
            resaved_clips += 1
        elif d.startswith(("+ clip ", "- clip ", "~ clip ")):
            if w != TIDY:
                clips[d[0]] += 1
        elif d.startswith("renamed:"):
            old, _, new = d.partition(": ")[2].partition(" -> ")
            parts.append(_Part(f"renamed “{old.strip(chr(34))}” to “{new.strip(chr(34))}”", TIDY))
    for dev in devices_changed:
        parts.append(_Part(f"{dev} on {name} tweaked", SOUND))
    for dev in devices_resaved:
        if dev not in devices_changed:
            parts.append(_Part(f"{dev} on {name} tweaked", TIDY))
    for dev, live in devices_newer.items():
        if dev not in devices_changed and dev not in devices_resaved:
            parts.append(_Part(f"new {dev} settings from Live {live} on {name}", TIDY))
    n_clips = sum(clips.values())
    if n_clips:
        if clips["+"] == n_clips:
            what = "new clip" if n_clips == 1 else f"{n_clips} new clips"
        else:
            what = "1 clip changed" if n_clips == 1 else f"{n_clips} clips changed"
        parts.append(_Part(f"{name}: {what}", ARRANGEMENT))
    elif resaved_clips:
        what = "1 clip changed" if resaved_clips == 1 else f"{resaved_clips} clips changed"
        parts.append(_Part(f"{name}: {what}", TIDY))
    return parts


def _musical_clip_change(d: str) -> bool:
    """Whether a "~ clip" line names a part a musician changes (notes, loop,
    warp markers...), not only Live's own elements."""
    what = d[d.rfind(": ") + 2 :].removesuffix(" changed")
    return any(p in _CLIP_PARTS for p in what.split(", "))


def _global_parts(lines: list[str]) -> list[_Part]:
    parts = []
    for g in lines:
        if g.startswith("tempo: "):
            a, _, b = g[len("tempo: "):].partition(" -> ")
            va, vb = _num(a), _num(b)
            text = f"tempo {_plain(va)} → {_plain(vb)} BPM" if va is not None and vb is not None else "tempo changed"
            parts.append(_Part(text, ARRANGEMENT))
        elif g.startswith("main track "):
            parts.append(_Part("main track automation changed", MIX))
        elif g.endswith(" changed"):
            sec = g.removesuffix(" changed")
            text, weight = _SECTIONS.get(sec, (sec, ARRANGEMENT))
            parts.append(_Part(f"{text} changed", weight))
    return parts


def summarize(sets: list[SetDiff], added: list[str] | None = None, deleted: list[str] | None = None,
              other: int = 0) -> str:
    """One line saying what a version changed.

    Args:
        sets: The diffs of the sets it changed.
        added: Paths of the files it added (samples are counted).
        deleted: Paths of the files it deleted.
        other: How many other files it changed (neither a set nor a sample).

    Returns:
        The line, capitalized, or "" when there's nothing worth naming.
    """
    added, deleted = added or [], deleted or []
    parts: list[_Part] = []
    for d in sets:
        parts += _global_parts(d.global_changes)
        for tc in d.track_changes:
            parts += _track_parts(tc)
    new_samples = sum(p.lower().endswith(SAMPLE_EXTS) for p in added)
    gone_samples = sum(p.lower().endswith(SAMPLE_EXTS) for p in deleted)
    if new_samples:
        parts.append(_Part("1 new sample" if new_samples == 1 else f"{new_samples} new samples", SOUND))
    if gone_samples:
        parts.append(_Part("1 sample removed" if gone_samples == 1 else f"{gone_samples} samples removed", SOUND))
    others = other + (len(added) - new_samples) + (len(deleted) - gone_samples)
    if not parts and others:
        return "1 file changed" if others == 1 else f"{others} files changed"
    if not parts:
        return ""
    seen: set[str] = set()
    unique: list[_Part] = []
    for p in parts:
        if p.text not in seen:
            seen.add(p.text)
            unique.append(p)
    unique.sort(key=lambda p: -_RANK[p.weight])  # (stable: in the set's own order within a weight)
    named = [p.text for p in unique[:MAX_PARTS]]
    rest = len(unique) - len(named)
    line = ", ".join(named)
    if rest:
        line += f", and {rest} more change{'s' if rest > 1 else ''}"
    return line[0].upper() + line[1:]
