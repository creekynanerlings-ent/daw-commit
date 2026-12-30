"""A version's changes in one plain-English line (diff/summary.py)."""

from __future__ import annotations

from dawcommit.diff.diff import SetDiff, TrackChange
from dawcommit.diff.summary import summarize


def _set(globals_=(), *tracks: TrackChange) -> SetDiff:
    return SetDiff(global_changes=list(globals_), track_changes=list(tracks))


def test_biggest_first_in_plain_words():
    d = _set(["tempo: 120.0 -> 124.0"],
             TrackChange("12", "Bass", "MidiTrack", "modified", ["mixer volume: +0.0 dB -> -14.0 dB"]),
             TrackChange("16", "Vocal chop", "AudioTrack", "added", ["devices: (none)"]))
    assert summarize([d]) == "Tempo 120 → 124 BPM, new track “Vocal chop”, Bass down 14 dB"


def test_volume_up_and_odd_values():
    up = TrackChange("1", "Kick", "AudioTrack", "modified", ["mixer volume: -6.0 dB -> -3.5 dB"])
    assert summarize([_set((), up)]) == "Kick up 2.5 dB"
    silent = TrackChange("1", "Kick", "AudioTrack", "modified", ["mixer volume: -inf dB -> -3.0 dB"])
    assert summarize([_set((), silent)]) == "Kick volume changed"


def test_devices_clips_and_renames():
    t = TrackChange("3", "Lead", "MidiTrack", "modified", [
        "+ device Reverb", "- device Saturator", "~ device EQ Eight: params Gain",
        '+ clip "A" arrangement 0-4', '+ clip "B" arrangement 4-8', 'renamed: "Synth" -> "Lead"'])
    line = summarize([_set((), t)])
    assert line.startswith("Lead: 2 new clips, Reverb on Lead, Saturator off Lead, and 2 more changes")


def test_a_plugin_resaving_itself_is_left_out():
    t = TrackChange("3", "Pad", "MidiTrack", "modified", ["~ device Vital (Vst3): plugin state changed (opaque)"])
    assert summarize([_set((), t)]) == ""


def test_samples_and_other_files_are_counted():
    assert summarize([], added=["Samples/Kick.wav", "Samples/Snare.aif"]) == "2 new samples"
    assert summarize([], deleted=["Samples/Old.wav"], other=1) == "1 sample removed"
    assert summarize([], added=["lyrics.txt"], other=2) == "3 files changed"
    assert summarize([]) == ""


def test_a_named_device_by_its_name():
    t = TrackChange("2", "Drum", "MidiTrack", "modified", ['+ device DrumGroupDevice "909 Core Kit"'])
    assert summarize([_set((), t)]) == "909 Core Kit on Drum"


def test_what_a_newer_live_changes_by_itself_comes_after_what_the_musician_did():
    # (from a live test: the set saved in Live 12.4 after 12.3, with one real
    # change, the Audios group 6 dB down, which the line used to leave out)
    d = _set(["main changed", "grooves changed"],
             TrackChange("15", "MIDI Tracks", "GroupTrack", "modified", ["~ other changes"]),
             TrackChange("12", "2-Basic Saturated Bass", "MidiTrack", "modified", [
                 '~ device InstrumentGroupDevice "Basic Saturated Bass": 30 internal value(s) changed',
                 '~ clip "Arp Bells" arrangement: AutomationEnvelopesListWrapper changed',
                 '~ clip "Arp Bells" session[2]: AutomationEnvelopesListWrapper changed']),
             TrackChange("16", "Audios", "GroupTrack", "modified", ["mixer volume: +0.0 dB -> -6.0 dB"]),
             TrackChange("8", "5-80s Beat", "AudioTrack", "modified", [
                 '~ clip "80s Beat" arrangement: AutomationEnvelopesListWrapper, SampleRef changed']),
             TrackChange("2", "A-Reverb", "ReturnTrack", "modified", ["~ device Reverb: 3 internal value(s) changed"]),
             TrackChange("3", "B-Delay", "ReturnTrack", "modified", [
                 '~ device Delay "Delay": params Modulation_Morph, Modulation_Time']))
    assert summarize([d]) == "Delay on B-Delay tweaked, Audios down 6 dB, main track changed, and 5 more changes"


def test_a_clip_with_real_changes_and_scenes_still_count_as_arrangement():
    t = TrackChange("3", "Lead", "MidiTrack", "modified", [
        "mixer volume: +0.0 dB -> -3.0 dB", '~ clip "Hook" arrangement: notes, SampleRef changed'])
    assert summarize([_set(["scenes changed", "locators changed"], t)]) == \
        "Scenes changed, Lead: 1 clip changed, Lead down 3 dB, and 1 more change"
