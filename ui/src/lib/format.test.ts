import { describe, expect, it } from 'vitest'
import { ago, changeSummary, details, groupSetChanges, mark, short, title, plainChange } from './format'

describe('format', () => {
  it('splits a message as R3V does', () => {
    expect(title('Fix the drums\n\nThey were loud.')).toBe('Fix the drums')
    expect(details('Fix the drums\n\nThey were loud.\n')).toBe('They were loud.')
    expect(details('one line')).toBe('')
    expect(short('684c8d637ddd3e16')).toBe('684c8d63')
  })

  it('says how long ago', () => {
    const now = new Date('2026-12-11T12:00:00Z')
    expect(ago('2026-12-11T11:59:50Z', now)).toBe('just now')
    expect(ago('2026-12-11T11:30:00Z', now)).toBe('30 min ago')
    expect(ago('2026-12-11T09:00:00Z', now)).toBe('3 h ago')
    expect(ago('2026-12-10T10:00:00Z', now)).toBe('yesterday')
    expect(ago('not a time', now)).toBe('not a time')
    // (local times) the day before at 8 AM is yesterday; two days before at 5 PM is a date
    const tenAm = new Date(2026, 11, 22, 10, 0)
    expect(ago(new Date(2026, 11, 21, 8, 0).toISOString(), tenAm)).toBe('yesterday')
    expect(ago(new Date(2026, 11, 20, 17, 33).toISOString(), tenAm)).not.toBe('yesterday')
    expect(ago(new Date(2026, 11, 20, 17, 33).toISOString(), tenAm)).toMatch(/20/)
  })

  it('sums up changes', () => {
    expect(changeSummary([])).toBe('No changes')
    expect(changeSummary([{ path: 'a.wav', status: 'added' }])).toBe('1 file changed')
    expect(changeSummary([{ path: 'Song.als', status: 'modified' }, { path: 'b', status: 'added' }]))
      .toBe('2 files changed · 1 set')
  })

  it('groups a set diff by track', () => {
    const g = groupSetChanges(['~ tempo: 120 -> 111', '+ MidiTrack "Bass" (id 3)', '    devices: (none)',
      '~ AudioTrack "Drums" (id 8)', '    + device Reverb', '    - clip "x" arrangement 0-8'])
    expect(g.map(x => x.head)).toEqual(['~ tempo: 120 -> 111', '+ MidiTrack "Bass" (id 3)', '~ AudioTrack "Drums" (id 8)'])
    expect(g[2].details).toEqual(['+ device Reverb', '- clip "x" arrangement 0-8'])
    expect([mark('+ x'), mark('- x'), mark('~ x'), mark('renamed: a')]).toEqual(['add', 'del', 'mod', 'mod'])
  })
})

describe('plainChange', () => {
  it('says R3V’s change lines the way Live says them', () => {
    expect(plainChange('~ MidiTrack "Bass" (id 13)')).toBe('Bass (MIDI track)')
    expect(plainChange('+ AudioTrack "6 ExternalSample" (id 16)')).toBe('6 ExternalSample (audio track)')
    expect(plainChange('    ~ mixer volume: +0.0 dB -> -14.0 dB')).toBe('Volume: 0 dB → −14 dB')
    expect(plainChange('~ tempo: 120.0 -> 124.0')).toBe('Tempo 120 → 124 BPM')
    expect(plainChange('    + device Reverb')).toBe('Reverb added')
    expect(plainChange('    - device EQ Eight')).toBe('EQ Eight removed')
    expect(plainChange('    ~ device Vital (Vst3): settings changed')).toBe('Vital (VST3): settings changed')
    expect(plainChange('    ~ device Operator: params Volume, Tone')).toBe('Operator: Volume, Tone changed')
    expect(plainChange('    devices: (none)')).toBe('No devices')
    expect(plainChange('    + clip "Hook" session 0-4')).toBe('Clip “Hook” added (session, beats 0–4)')
    expect(plainChange('    ~ automation Volume')).toBe('Automation for Volume changed')
    expect(plainChange('    renamed: "Bass" -> "Sub"')).toBe('Renamed “Bass” → “Sub”')
    expect(plainChange('~ track order changed')).toBe('Track order changed')
  })
})
