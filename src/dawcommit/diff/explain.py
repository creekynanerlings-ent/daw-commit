"""What changed in a Live Set, said exactly: DAW Commit's own lines on top
of R3V's set diff (diff.py, which stays as R3V has it).

R3V names what changed; this says how:

- a device's settings with their values, before and after ("Threshold
  −12 → −18"), a preset that changed, a device turned off, the devices'
  order, a rack's macros by their names;
- a plug-in's settings added with Live's Configure, as a share of each
  knob's range ("Filter Cutoff 42% → 61%"), and its sealed settings only
  when no named one explains the change;
- each sample a clip or a device plays: edited, swapped, moved, renamed,
  or pointed at DAW Commit's kept copy, the last three marked "same
  sound". Live's own notes about a sample (dates, browser hints) are
  never shown, and a clip whose only change is those isn't listed.

The lines keep R3V's form ("~ device <label>: ...", "~ clip "<name>"
<where>: ..."), so the window (format.plainChange), the weights and the
plain-words summaries read them as they read R3V's.
"""

from __future__ import annotations

import copy
import math
import re

from ..als.als import LiveSet, Track, device_label
from ..als.xmltree import Node
from .diff import SetDiff, TrackChange, leaves

# How many same-sound sample lines a track lists one by one; more are one line.
MAX_SAME_SOUND_LINES = 3

_ARROW = " -> "


# --- values ---


def words(name: str) -> str:
    """A parameter's name as words: "Modulation_SyncedRate" is "Modulation
    synced rate" (format.ts words, the same)."""
    w = name.replace("_", " ")
    w = re.sub(r"([a-z0-9])([A-Z])", r"\1 \2", w)
    w = re.sub(r"([A-Z]+)([A-Z][a-z])", r"\1 \2", w)
    w = re.sub(r"\s+", " ", w).strip()
    return w[:1] + w[1:].lower()


def number(v: str) -> str:
    """A value as Live stores it, for people: "-12.0000019" is "−12", "0.5"
    is "0.5", "true" is "on"."""
    if v in ("true", "false"):
        return "on" if v == "true" else "off"
    try:
        f = float(v)
    except ValueError:
        return v
    if not math.isfinite(f):
        return v
    a = abs(f)
    digits = 0 if a >= 100 else 1 if a >= 10 else 2 if a >= 0.1 or a == 0 else 3
    text = f"{f:.{digits}f}".rstrip("0").rstrip(".") if digits else f"{f:.0f}"
    if text in ("-0", ""):
        text = "0"
    return text.replace("-", "−")


def share(v: str) -> str:
    """A plug-in knob's value (0 to 1) as a share of its range: "0.42" is "42%"."""
    try:
        return f"{round(float(v) * 100)}%"
    except ValueError:
        return v


# --- samples ---


def _sample_of(sr: Node) -> dict[str, str]:
    fr = sr.child("FileRef")
    get = (lambda p: fr.val(p, "")) if fr is not None else (lambda p: "")
    path = get("Path") or get("RelativePath")
    name = re.split(r"[\\/]", path)[-1] if path else ""
    rel_type, rel = get("RelativePathType"), get("RelativePath")
    if rel_type == "3" and rel:  # in the project: its folder there
        where = "/".join(rel.replace("\\", "/").split("/")[:-1]) or "the project"
    else:
        parts = [p for p in re.split(r"[\\/]", path) if p]
        where = parts[-2] if len(parts) >= 2 else ""
    return {"name": name, "path": path.replace("\\", "/"), "where": where, "crc": get("OriginalCrc"),
            "size": get("OriginalFileSize"), "length": sr.val("DefaultDuration", "")}


def _same_audio(a: dict[str, str], b: dict[str, str]) -> bool:
    if a["crc"] and b["crc"] and a["crc"] != "0" and b["crc"] != "0":
        return a["crc"] == b["crc"] and a["size"] == b["size"]
    return a["size"] == b["size"] and a["length"] == b["length"]


def sample_change(a: Node, b: Node) -> tuple[str, bool] | None:
    """What happened to the sample a clip or device plays, and whether it
    sounds the same; None when only Live's own notes about it changed.

    Args:
        a: The SampleRef in the older set.
        b: The SampleRef in the newer set.
    """
    sa, sb = _sample_of(a), _sample_of(b)
    if not _same_audio(sa, sb):
        if sa["name"] == sb["name"]:
            return f"{sb['name']} was edited", False
        return f"sample swapped, {sa['name']}{_ARROW}{sb['name']}", False
    if sa["path"] == sb["path"]:
        return None
    if sa["name"] != sb["name"]:
        return f"{sa['name']} renamed to {sb['name']} (same sound)", True
    if "/.r3v/" in sb["path"]:
        return f"{sb['name']} now plays DAW Commit's kept copy (same sound)", True
    return f"{sb['name']} moved, {sa['where'] or 'elsewhere'}{_ARROW}{sb['where'] or 'elsewhere'} (same sound)", True


def _clip_key(c) -> str:
    return f'{c.kind}|{c.name}|{c.location}|{c.start!r}|{c.end!r}'


def _sample_lines(ta: Track, tb: Track) -> tuple[dict[str, list[tuple[str, bool]]], list[tuple[str, bool]]]:
    """The sample lines of a track's clips (by clip) and of its devices."""
    by_clip: dict[str, list[tuple[str, bool]]] = {}
    ca = {_clip_key(c): c for c in ta.clips()}
    for c in tb.clips():
        old = ca.get(_clip_key(c))
        if old is None:
            continue
        ra, rb = list(old.elem.iter("SampleRef")), list(c.elem.iter("SampleRef"))
        for x, y in zip(ra, rb, strict=False):
            ch = sample_change(x, y)
            if ch:
                by_clip.setdefault(f'clip "{c.name}" {c.location}', []).append(ch)
    devices: list[tuple[str, bool]] = []
    da, db = ta.devices(), tb.devices()
    if [device_label(d) for d in da] == [device_label(d) for d in db]:
        for x, y in zip(da, db, strict=False):
            for sx, sy in zip(x.iter("SampleRef"), y.iter("SampleRef"), strict=False):
                ch = sample_change(sx, sy)
                if ch:
                    devices.append((f"device {device_label(y)}: {ch[0]}", ch[1]))
    return by_clip, devices


# --- devices ---


def _preset(d: Node) -> str:
    """The preset a device was last loaded from, by name ("" when none)."""
    for tag in ("LastPresetRef", "AbletonDefaultPresetRef"):
        ref = d.child(tag)
        if ref is not None:
            for fr in ref.iter("FileRef"):
                path = fr.val("Path", "") or fr.val("RelativePath", "")
                if path:
                    name = re.split(r"[\\/]", path)[-1]
                    return re.sub(r"\.(adv|adg|fxp|fxb|vstpreset|aupreset)$", "", name, flags=re.I)
    desc = d.child("PluginDesc")
    if desc is not None:
        for e in desc.iter():
            if e.tag.endswith("Preset"):
                n = e.val("Name", "") or e.val("PresetName", "")
                if n:
                    return n
    return ""


def _param_names(d: Node) -> dict[str, str]:
    """Macro knobs' own names: {"MacroControls.0": "Drive"}."""
    out = {}
    for e in d.children:
        m = re.fullmatch(r"MacroDisplayNames\.(\d+)", e.tag)
        if m and e.attr("Value"):
            out[f"MacroControls.{m.group(1)}"] = e.attr("Value")
    return out


def _live_device_lines(a: Node, b: Node, label: str) -> list[str]:
    la, lb = leaves(a), leaves(b)
    names = _param_names(b)
    out, values = [], []
    pa, pb = _preset(a), _preset(b)
    if pa != pb and pb:
        out.append(f"~ device {label}: preset {pa or 'none'}{_ARROW}{pb}")
    for k in sorted(la.keys() | lb.keys()):
        if not k.endswith("/Manual@Value") or k.count("/") != 2 or "/SampleRef/" in k:
            continue  # (a parameter of this device itself, not of one inside it)
        va, vb = la.get(k, ""), lb.get(k, "")
        if va == vb:
            continue
        p = k.split("/")[1]
        if p == "On":
            out.append(f"~ device {label}: turned {'on' if vb == 'true' else 'off'}")
            continue
        name = ("Macro " + names[p]) if p in names else words(p)
        values.append(f"{name} {number(va)}{_ARROW}{number(vb)}")
    if values:
        out.append(f"~ device {label}: values " + ", ".join(values))
    return out


def _plugin_lines(a: Node, b: Node, label: str) -> list[str]:
    def params(d: Node) -> dict[str, str]:
        return {p.val("ParameterName", ""): p.val("ParameterValue/Manual", "") for p in d.iter("PluginFloatParameter")}

    out = []
    pa, pb = _preset(a), _preset(b)
    if pa != pb and pb:
        out.append(f"~ device {label}: preset {pa or 'none'}{_ARROW}{pb}")
    on_a, on_b = a.val("On/Manual", ""), b.val("On/Manual", "")
    if on_a != on_b and on_b:
        out.append(f"~ device {label}: turned {'on' if on_b == 'true' else 'off'}")
    xa, xb = params(a), params(b)
    values = [f"{words(k) if '_' in k else k} {share(xa.get(k, ''))}{_ARROW}{share(xb.get(k, ''))}"
              for k in sorted(xa.keys() | xb.keys()) if xa.get(k) != xb.get(k)]
    if values:
        out.append(f"~ device {label}: values " + ", ".join(values))
    elif not out:
        def state(d: Node) -> list[str]:
            # (VST2 and AU keep it in Buffer, VST3 in ProcessorState and ControllerState)
            return [(e.text or "").strip() for e in d.iter() if e.tag in ("Buffer", "ProcessorState", "ControllerState")]

        # Its sealed settings changed, or something Live keeps about it.
        out.append(f"~ device {label}: " + ("plugin state changed (opaque)" if state(a) != state(b)
                                            else "settings changed"))
    return out


def _device_lines(ta: Track, tb: Track, r3v: list[str]) -> list[str]:
    da, db = ta.devices(), tb.devices()
    na, nb = [device_label(d) for d in da], [device_label(d) for d in db]
    r3v_device = [d for d in r3v if d.startswith(("+ device ", "- device ", "~ device "))]
    if na != nb:
        if sorted(na) == sorted(nb):  # the same devices, in another order
            return [f"~ devices reordered: {' | '.join(na)}{_ARROW}{' | '.join(nb)}"]
        return r3v_device  # added or removed: as R3V says it
    out = []
    from ..als.fingerprint import fingerprint

    for x, y, label in zip(da, db, nb, strict=False):
        if fingerprint(x) == fingerprint(y):
            continue
        mine = _plugin_lines(x, y, label) if x.tag == "PluginDevice" else _live_device_lines(x, y, label)
        if mine:
            out += mine
            continue
        la, lb = leaves(x), leaves(y)
        if all("/SampleRef/" in k for k in la.keys() | lb.keys() if la.get(k) != lb.get(k)):
            continue  # only Live's notes about its sample (a sample change has its own line)
        # Values this can't name (inside a rack's chains, say): as R3V says it.
        out += [d for d in r3v_device if d.startswith(f"~ device {label}:")]
    return out


# --- a track, a set ---


def _clip_lines(r3v: list[str], by_clip: dict[str, list[tuple[str, bool]]]) -> list[str]:
    out = []
    done = set()
    for d in r3v:
        m = re.match(r'^~ (clip ".*" \S+): (.*) changed$', d)
        if not m:
            if d.startswith(("+ clip ", "- clip ")):
                out.append(d)
            continue
        key, parts = m.group(1), [p for p in m.group(2).split(", ") if p != "SampleRef"]
        if parts:
            out.append(f"~ {key}: {', '.join(parts)} changed")
        for text, _same in by_clip.get(key, []):
            out.append(f"~ {key}: {text}")
        done.add(key)
    for key, changes in by_clip.items():  # (a sample that only moved: R3V doesn't see it)
        if key not in done:
            out += [f"~ {key}: {text}" for text, _same in changes]
    return out


def _fold_same_sound(lines: list[str]) -> list[str]:
    """More than a few samples that sound the same (Collect All and Save
    moves them all): one line for them."""
    same = [l for l in lines if l.endswith("(same sound)")]
    if len(same) <= MAX_SAME_SOUND_LINES:
        return lines
    rest = [l for l in lines if not l.endswith("(same sound)")]
    names = [re.sub(r"^.*?: (.*?) (moved|now plays|renamed).*$", r"\1", l) for l in same]
    moves = {re.sub(r"^.* moved, (.*) \(same sound\)$", r"\1", l) for l in same if " moved, " in l}
    where = f", {moves.pop()}" if len(moves) == 1 else ""
    shown = ", ".join(names[:3]) + (f" and {len(names) - 3} more" if len(names) > 3 else "")
    return rest + [f"~ {len(same)} samples moved{where} (same sound): {shown}"]


def _track_lines(ta: Track, tb: Track, r3v: list[str]) -> list[str]:
    by_clip, device_samples = _sample_lines(ta, tb)
    keep = [d for d in r3v if not d.startswith(("+ device ", "- device ", "~ device ", "+ clip ", "- clip ",
                                                "~ clip ", "devices:"))]
    keep = [d for d in keep if d != "~ other changes"]
    lines = _device_lines(ta, tb, r3v)
    lines += [f"~ {text}" for text, _same in device_samples]
    lines += _clip_lines(r3v, by_clip)
    lines += keep
    # What changes the sound first; then what only moved.
    lines = [l for l in lines if not l.endswith("(same sound)")] + [l for l in lines if l.endswith("(same sound)")]
    if not lines and "~ other changes" in r3v:
        return ["~ other changes"]
    return _fold_same_sound(lines)


def explain(a: LiveSet, b: LiveSet, d: SetDiff) -> SetDiff:
    """A set diff with DAW Commit's exact lines: see the module's docstring.

    Args:
        a: The older set.
        b: The newer set.
        d: R3V's diff of the two (diff.diff), left as it is.

    Returns:
        A new SetDiff: the same set-wide changes and tracks, each modified
        track's lines said exactly, tracks whose only change was Live's own
        notes about a sample left out, and tracks whose samples only moved
        (which R3V doesn't see) added.
    """
    out = copy.copy(d)
    out.global_changes = list(d.global_changes)
    out.track_changes = []
    ta, tb = a.track_by_id(), b.track_by_id()
    seen = set()
    for tc in d.track_changes:
        seen.add(tc.track_id)
        if tc.status != "modified" or tc.track_id not in ta or tc.track_id not in tb:
            out.track_changes.append(tc)
            continue
        lines = _track_lines(ta[tc.track_id], tb[tc.track_id], tc.details)
        if lines:
            out.track_changes.append(TrackChange(tc.track_id, tc.name, tc.kind, tc.status, lines))
    for t in b.tracks():
        if t.id in seen or t.id not in ta:
            continue
        lines = _track_lines(ta[t.id], t, [])
        if lines:
            out.track_changes.append(TrackChange(t.id, t.name, t.kind, "modified", lines))
    return out
