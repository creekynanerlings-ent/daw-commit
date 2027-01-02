"""DAW Commit's exact lines on top of R3V's set diff (diff/explain.py)."""

import gzip
import re

import pytest

from dawcommit.als.als import LiveSet
from dawcommit.diff.diff import diff
from dawcommit.diff.explain import explain, number, sample_change, share, words
from dawcommit.diff.summary import summarize

from ...conftest import UPSTREAM

LIVE = UPSTREAM / "testdata" / "live"
SAMPLE = "80s Beat 90 bpm.wav"


def raw(name: str) -> str:
    p = LIVE / name
    if not p.exists():
        pytest.skip("upstream/r3v submodule not checked out")
    return gzip.decompress(p.read_bytes()).decode("utf-8")


def as_set(xml: str) -> LiveSet:
    return LiveSet.from_gzip(gzip.compress(xml.encode("utf-8")))


def lines(a: str, b: str) -> tuple[list[str], list[str]]:
    """R3V's lines and DAW Commit's, for two sets as XML."""
    sa, sb = as_set(a), as_set(b)
    d = diff(sa, sb)
    split = lambda t: [l.strip() for l in t.split("\n") if l.strip() and l != "(no changes)"]  # noqa: E731
    return split(d.render()), split(explain(sa, sb, d).render())


def first_sample(xml: str, change) -> str:
    """xml with the first clip sample's own FileRef changed by change(fileref text)."""
    m = re.search(r"<SampleRef>\s*<FileRef>.*?</FileRef>", xml, re.S)
    assert m
    return xml[: m.start()] + change(m.group(0)) + xml[m.end():]


def path_to(new_dir: str):
    def change(fr: str) -> str:
        m = re.search(r'<Path Value="[^"]*/([^"/]*)" />', fr)
        name = m.group(1) if m else SAMPLE
        fr = re.sub(r'<RelativePathType Value="\d+" />', '<RelativePathType Value="1" />', fr)
        fr = re.sub(r'<RelativePath Value="[^"]*" />', f'<RelativePath Value="{new_dir}/{name}" />', fr)
        return re.sub(r'<Path Value="[^"]*" />', f'<Path Value="/Users/sam/{new_dir}/{name}" />', fr)
    return change


def test_words_and_numbers():
    assert words("Modulation_SyncedRate") == "Modulation synced rate"
    assert words("DryWet") == "Dry wet"
    assert number("-12.0000019") == "−12"
    assert number("0.5") == "0.5"
    assert number("440.123") == "440"
    assert number("true") == "on"
    assert share("0.4249") == "42%"


def test_a_moved_sample_is_said_to_sound_the_same():
    a = raw("SampleAbletonProject_v2.als")
    b = first_sample(a, path_to("Music/Moved"))
    r3v, ours = lines(a, b)
    assert not any("moved" in l for l in r3v)  # (R3V doesn't see a sample that only moved)
    assert any(l.endswith(f"{SAMPLE} moved, Full -> Moved (same sound)") for l in ours), ours
    assert not any("SampleRef" in l or "sample details" in l for l in ours)


def test_an_edited_sample_and_a_swapped_one():
    a = raw("SampleAbletonProject_v2.als")
    edited = first_sample(a, lambda fr: fr.replace('<OriginalCrc Value="15814" />', '<OriginalCrc Value="999" />'))
    _, ours = lines(a, edited)
    assert any(l.endswith(f"{SAMPLE} was edited") for l in ours), ours

    def swap(fr: str) -> str:
        fr = fr.replace(SAMPLE, "Breakbeat.wav")
        return fr.replace('<OriginalCrc Value="15814" />', '<OriginalCrc Value="1" />')

    _, ours = lines(a, first_sample(a, swap))
    assert any(l.endswith(f"sample swapped, {SAMPLE} -> Breakbeat.wav") for l in ours), ours


def test_a_sample_pointed_at_the_kept_copy():
    a = raw("SampleAbletonProject_v2.als")
    _, ours = lines(a, first_sample(a, path_to("Night Bus Project/.r3v/external/ab12")))
    assert any(l.endswith(f"{SAMPLE} now plays DAW Commit's kept copy (same sound)") for l in ours), ours


def test_only_lives_notes_about_a_sample_show_nothing():
    a = raw("SampleAbletonProject_v2.als")
    m = re.search(r'<LastModDate Value="\d+" />', a)
    assert m
    b = a[: m.start()] + '<LastModDate Value="1" />' + a[m.end():]
    r3v, ours = lines(a, b)
    assert r3v  # R3V calls it a clip change
    assert ours == [], ours


def test_moved_samples_are_listed_after_what_changes_the_sound():
    a = raw("SampleAbletonProject_v2.als")
    b = re.sub(r'(<SampleRef>\s*<FileRef>.*?</FileRef>)', lambda m: path_to("Imported")(m.group(1)), a, flags=re.S)
    _, ours = lines(a, b)
    moved = [l for l in ours if l.endswith("(same sound)")]
    assert moved and all(", Full -> Imported" in l or "-> Imported" in l for l in moved), ours
    assert not any("renamed" in l for l in ours)


def test_many_moved_samples_on_a_track_are_one_line():
    from dawcommit.diff.explain import _fold_same_sound

    many = [f'~ clip "C{i}" arrangement: S{i}.wav moved, Desktop -> Samples/Imported (same sound)' for i in range(5)]
    out = _fold_same_sound(["~ device Amp: values Gain 1 -> 2", *many])
    assert out == ["~ device Amp: values Gain 1 -> 2",
                   "~ 5 samples moved, Desktop -> Samples/Imported (same sound): S0.wav, S1.wav, S2.wav and 2 more"]


def test_plug_in_values_and_sealed_settings():
    a, b = raw("SampleAbletonProject.als"), raw("SampleAbletonProject_v2.als")
    _, ours = lines(a, b)
    assert "~ device Vital (Vst3): values Compressor Switch 0% -> 12%" in ours
    # v3 changes only Vital's sealed (VST3) state.
    _, ours = lines(b, raw("SampleAbletonProject_v3.als"))
    assert "~ device Vital (Vst3): plugin state changed (opaque)" in ours, ours


def test_daw_commits_own_device_changing_is_left_out():
    # (the plug-in keeps which song it shows: nothing a musician changed)
    ours_name = lambda x: x.replace('<Name Value="Vital" />', '<Name Value="DAW Commit" />')  # noqa: E731
    b, c = raw("SampleAbletonProject_v2.als"), raw("SampleAbletonProject_v3.als")
    assert '<Name Value="Vital" />' in b
    _, ours = lines(ours_name(b), ours_name(c))
    assert not [line for line in ours if "DAW Commit" in line], ours


def test_a_live_device_value_before_and_after():
    a = raw("Split-B.als")
    m = re.search(r"<Amp\b.*?</Amp>", a, re.S)
    if m is None:
        pytest.skip("no Amp in the test set")
    amp = m.group(0)
    g = re.search(r"(<Gain>.*?<Manual Value=\")([^\"]+)(\" />)", amp, re.S)
    assert g
    new_amp = amp[: g.start(2)] + "0.25" + amp[g.end(2):]
    _, ours = lines(a, a.replace(amp, new_amp))
    assert any(re.search(r"~ device Amp: values Gain [^ ]+ -> 0\.25", l) for l in ours), ours


def test_r3vs_own_lines_are_left_as_they_are():
    a, b = raw("Split-A.als"), raw("Split-B.als")
    sa, sb = as_set(a), as_set(b)
    d = diff(sa, sb)
    before = d.render()
    explain(sa, sb, d)
    assert d.render() == before


def test_the_summary_leaves_out_lives_notes_about_samples():
    a = raw("SampleAbletonProject_v2.als")
    m = re.search(r'<LastModDate Value="\d+" />', a)
    assert m
    sa, sb = as_set(a), as_set(a[: m.start()] + '<LastModDate Value="1" />' + a[m.end():])
    assert summarize([explain(sa, sb, diff(sa, sb))]) == ""


def test_sample_change_by_size_when_live_kept_no_crc():
    from dawcommit.als.xmltree import parse

    def ref(path: str, size: str) -> str:
        return (f'<SampleRef><FileRef><Path Value="{path}" /><OriginalFileSize Value="{size}" />'
                f'<OriginalCrc Value="0" /></FileRef><DefaultDuration Value="10" /></SampleRef>')

    a = parse(ref("/a/Kick.wav", "100").encode())
    assert sample_change(a, parse(ref("/a/Kick.wav", "100").encode())) is None
    assert sample_change(a, parse(ref("/a/Kick.wav", "120").encode())) == ("Kick.wav was edited", False)
    assert sample_change(a, parse(ref("/b/Kick.wav", "100").encode())) == ("Kick.wav moved, a -> b (same sound)", True)


def test_a_sample_at_the_same_place_in_a_moved_project_is_no_change():
    from dawcommit.als.xmltree import parse

    def ref(path: str, rel: str) -> str:
        return (f'<SampleRef><FileRef><RelativePathType Value="3" /><RelativePath Value="{rel}" />'
                f'<Path Value="{path}" /><OriginalFileSize Value="100" /><OriginalCrc Value="7" /></FileRef>'
                '<DefaultDuration Value="10" /></SampleRef>')

    old = parse(ref("/Music/Song Project/Samples/Full/Beat.wav", "Samples/Full/Beat.wav").encode())
    moved = parse(ref("/Drive/Song Project/Samples/Full/Beat.wav", "Samples/Full/Beat.wav").encode())
    assert sample_change(old, moved) is None  # (Live finds it by its place in the project)
    elsewhere = parse(ref("/Drive/Song Project/Samples/Other/Beat.wav", "Samples/Other/Beat.wav").encode())
    assert sample_change(old, elsewhere) == ("Beat.wav moved, Samples/Full -> Samples/Other (same sound)", True)


def _as_newer_live_saves_it(xml: str) -> str:
    """xml as Live 12.4 saves a set from 12.3: an empty AutomationEnvelopesListWrapper
    in each clip and in the groove pool, no NeedRefreeze notes, the Core
    Library's files where it's installed on a Mac."""
    wrap = '<AutomationEnvelopesListWrapper LomId="0" />'
    xml = xml.replace("</AudioClip>", wrap + "</AudioClip>").replace("</MidiClip>", wrap + "</MidiClip>")
    xml = xml.replace("</GroovePool>", wrap + "</GroovePool>")
    xml = re.sub(r"\s*<NeedRefreeze Value=\"\w+\" />", "", xml)
    xml = xml.replace("C:/ProgramData/Ableton/Live 12 Suite/Resources/Core Library/",
                      "/Applications/Ableton Live 12 Suite.app/Contents/App-Resources/Core Library/")
    return xml.replace('Creator="Ableton Live 12.3.1"', 'Creator="Ableton Live 12.4.17"')


def test_what_a_newer_live_adds_as_it_saves_is_no_change():
    a = raw("SampleAbletonProject_v2.als")
    theirs, ours = lines(a, _as_newer_live_saves_it(a))
    assert theirs  # (R3V sees changes: its lines stay as they are)
    assert ours == [], ours


def test_a_real_change_still_shows_after_a_newer_live_saves():
    a = raw("SampleAbletonProject_v2.als")
    b = _as_newer_live_saves_it(a).replace('<Tempo>', '<Tempo>', 1)
    b = re.sub(r'(<Tempo>.*?<Manual Value=")[^"]+', r"\g<1>140", b, count=1, flags=re.S)
    _, ours = lines(a, b)
    assert any(l.startswith("~ tempo: ") and l.endswith("-> 140") for l in ours), ours
    wrapped = b.replace('<AutomationEnvelopesListWrapper LomId="0" />',
                        '<AutomationEnvelopesListWrapper LomId="0"><Envelope /></AutomationEnvelopesListWrapper>', 1)
    _, ours = lines(a, wrapped)
    assert any("clip " in l and "automation" in l.lower() or "Wrapper" in l for l in ours), ours  # (not empty: said)


def test_settings_a_newer_live_adds_to_a_device_are_said_as_that():
    a = raw("SampleAbletonProject_v2.als")
    b = _as_newer_live_saves_it(a)
    m = re.search(r"<Reverb Id=\"\d+\">", b)
    assert m
    b = b[: m.end()] + '<Brand_New_Knob><Manual Value="0" /></Brand_New_Knob>' + b[m.end():]
    _, ours = lines(a, b)
    assert '~ device Reverb: new settings from Live 12.4.17, at their defaults' in ours, ours
    # The same knob, when it's there in both and turned: its value.
    a2 = a[: re.search(r"<Reverb Id=\"\d+\">", a).end()] + '<Brand_New_Knob><Manual Value="0" /></Brand_New_Knob>' \
        + a[re.search(r"<Reverb Id=\"\d+\">", a).end():]
    b2 = b.replace('<Brand_New_Knob><Manual Value="0" />', '<Brand_New_Knob><Manual Value="0.5" />')
    _, ours = lines(a2, b2)
    assert any(l.startswith("~ device Reverb: values Brand new knob 0 -> 0.5") for l in ours), ours


def test_the_summary_says_new_settings_from_a_newer_live_not_tweaked():
    a = raw("SampleAbletonProject_v2.als")
    b = _as_newer_live_saves_it(a)
    m = re.search(r"<Reverb Id=\"\d+\">", b)
    assert m
    b = b[: m.end()] + '<Brand_New_Knob><Manual Value="0" /></Brand_New_Knob>' + b[m.end():]
    sa, sb = as_set(a), as_set(b)
    said = summarize([explain(sa, sb, diff(sa, sb))])
    assert "new reverb settings from live 12.4.17" in said.lower() and "tweaked" not in said, said
