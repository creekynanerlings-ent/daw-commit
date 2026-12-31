// Small helpers the views share.

import type { Change, Version, Weight } from './types'

export const short = (id: string): string => (id || '').slice(0, 8)

/** A version's title: its message's first line. */
export const title = (message: string): string => (message || '').split('\n', 1)[0].trim()

/** A version's details: the message after its title, blank lines around it left out. */
export function details(message: string): string {
  const i = (message || '').indexOf('\n')
  return i < 0 ? '' : message.slice(i + 1).replace(/^[\r\n]+|[\r\n]+$/g, '')
}

/** "just now", "5 min ago", "3 h ago", "yesterday", else the date. */
export function ago(time: string, now: Date = new Date()): string {
  const t = new Date(time)
  if (isNaN(t.getTime())) return time
  const s = Math.round((now.getTime() - t.getTime()) / 1000)
  if (s < 45) return 'just now'
  if (s < 3600) return `${Math.round(s / 60)} min ago`
  if (s < 86400) return `${Math.round(s / 3600)} h ago`
  // By the calendar here, not by 24 h periods: two days ago at 5 PM is not
  // "yesterday" at 10 AM.
  const day = (d: Date) => new Date(d.getFullYear(), d.getMonth(), d.getDate()).getTime()
  if (Math.round((day(now) - day(t)) / 86400000) === 1) return 'yesterday'
  return t.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' })
}

export const WEIGHT_LABEL: Record<Weight, string> = {
  noise: 'plugin state',
  tidy: 'tidy',
  mix: 'mix',
  sound: 'sound',
  arrangement: 'arrangement',
}

/** How many files changed, said plainly. */
export function changeSummary(changes: Change[]): string {
  const n = changes.length
  if (n === 0) return 'No changes'
  const sets = changes.filter(c => c.path.toLowerCase().endsWith('.als')).length
  const what = n === 1 ? '1 file changed' : `${n} files changed`
  return sets ? `${what} · ${sets === 1 ? '1 set' : `${sets} sets`}` : what
}

/** A set's change lines grouped: a track line with its details under it. */
export function groupSetChanges(lines: string[]): { head: string; details: string[] }[] {
  const out: { head: string; details: string[] }[] = []
  for (const l of lines) {
    if (l.startsWith('    ') && out.length) out[out.length - 1].details.push(l.trim())
    else out.push({ head: l, details: [] })
  }
  return out
}

/** The mark of a change line: + added, - removed, ~ changed. */
export function mark(line: string): 'add' | 'del' | 'mod' {
  const c = line.trimStart()[0]
  return c === '+' ? 'add' : c === '-' ? 'del' : 'mod'
}

export const isMerge = (v: Version): boolean => v.parents.length > 1

/** A size for people: "740 KB", "3.7 GB". */
export function bytes(n: number): string {
  const units = ['bytes', 'KB', 'MB', 'GB', 'TB']
  let i = 0
  while (n >= 1000 && i < units.length - 1) {
    n /= 1000
    i++
  }
  return i === 0 ? `${n} bytes` : `${n < 10 ? n.toFixed(1) : Math.round(n)} ${units[i]}`
}

/** A file's status as a word, for its coloured label. */
export const STATUS_WORD: Record<string, string> = {
  added: 'New', untracked: 'New', modified: 'Changed', deleted: 'Removed', renamed: 'Moved',
}

/** A date and time, the same way everywhere: "Dec 20, 2026 at 3:05 PM". */
export function dateTime(time: string): string {
  const t = new Date(time)
  if (isNaN(t.getTime())) return time
  const d = t.toLocaleDateString(undefined, { year: 'numeric', month: 'short', day: 'numeric' })
  return `${d} at ${t.toLocaleTimeString(undefined, { hour: 'numeric', minute: '2-digit' })}`
}

const TRACK_KIND: Record<string, string> = { MidiTrack: 'MIDI track', AudioTrack: 'audio track', GroupTrack: 'group', ReturnTrack: 'return track' }
const cap = (s: string) => s.charAt(0).toUpperCase() + s.slice(1)
const quoted = (s: string) => s.replace(/"([^"]*)"/g, '“$1”')
/** Plug-in formats as people write them: (VST3), (AU). */
export const formats = (s: string) => s.replace(/\((Vst3|Vst|Au)\)/g, (_, f: string) => `(${f.toUpperCase()})`)

/** Live's names for its own devices, where the set's class name differs. */
const DEVICE_NAME: Record<string, string> = {
  InstrumentGroupDevice: 'Instrument Rack', AudioEffectGroupDevice: 'Audio Effect Rack',
  MidiEffectGroupDevice: 'MIDI Effect Rack', DrumGroupDevice: 'Drum Rack', Eq8: 'EQ Eight', Eq3: 'EQ Three',
  Compressor2: 'Compressor', GlueCompressor: 'Glue Compressor', AutoFilter: 'Auto Filter', AutoPan: 'Auto Pan',
  OriginalSimpler: 'Simpler', MultiSampler: 'Sampler', StereoGain: 'Utility', InstrumentVector: 'Wavetable',
  FilterDelay: 'Filter Delay', PingPongDelay: 'Ping Pong Delay', MidiArpeggiator: 'Arpeggiator',
  MidiChord: 'Chord', MidiScale: 'Scale', MidiNoteLength: 'Note Length', MidiPitcher: 'Pitch',
  MidiRandom: 'Random', MidiVelocity: 'Velocity', Hybrid: 'Hybrid Reverb', DrumBuss: 'Drum Buss',
}

/** The set-wide parts R3V compares whole, as Live calls them. */
const SECTION_NAME: Record<string, string> = {
  main: 'Main track', transport: 'Transport', locators: 'Locators', scenes: 'Scenes',
  grooves: 'Groove pool', sends_pre: 'Send settings',
}

/** A clip's parts R3V names by Live's own element names. */
const CLIP_PART: Record<string, string> = {
  AutomationEnvelopesListWrapper: 'automation', SampleRef: 'sample', content: 'its content',
}

/** "Modulation_SyncedRate" or "MixDirect" as words: "Modulation synced rate", "Mix direct". */
export function words(name: string): string {
  const w = name.replace(/_/g, ' ').replace(/([a-z0-9])([A-Z])/g, '$1 $2').replace(/([A-Z]+)([A-Z][a-z])/g, '$1 $2')
    .replace(/\s+/g, ' ').trim()
  return w.charAt(0) + w.slice(1).toLowerCase()
}

/** A list of names, the first few then how many more: "A, B, C and 3 more". */
function some(names: string[], more = false, shown = 3): string {
  const rest = names.length - shown + (more ? 1 : 0)
  const head = names.slice(0, shown).join(', ')
  if (names.length <= shown && !more) return head
  return more && names.length <= shown ? `${head} and more` : `${head} and ${rest} more`
}

/** R3V's device label as Live shows it: 'InstrumentGroupDevice "Bass"' is
 * "Bass (Instrument Rack)", 'Delay "Delay"' is "Delay", 'Vital (Vst3)' is
 * "Vital (VST3)". */
export function deviceName(label: string): string {
  const m = /^(\w+) "(.*)"$/.exec(label)
  if (m) {
    const kind = DEVICE_NAME[m[1]] ?? words(m[1]).replace(/^(.)/, (c) => c.toUpperCase())
    return m[2] === kind || m[2] === m[1] ? kind : `${m[2]} (${kind})`
  }
  if (/^\w+$/.test(label)) return DEVICE_NAME[label] ?? label
  return formats(label)
}

/** Where a clip is: "Arrangement", or "Session slot 3" (R3V counts from 0). */
function place(loc: string): string {
  const m = /^session\[(\d+)\]$/.exec(loc)
  return m ? `Session slot ${Number(m[1]) + 1}` : loc === 'arrangement' ? 'Arrangement' : loc
}

/** One of R3V's change lines (dcm diff) said the way Live says it: '~
 * MidiTrack "Bass" (id 13)' is "Bass (MIDI track)", "mixer volume: 0.0 dB
 * -> -14.0 dB" is "Volume 0 dB → −14 dB", "+ device Reverb" is "Reverb
 * added". The engine's own words stay R3V's; this is only how the window
 * shows them. */
export function plainChange(line: string): string {
  const kind = mark(line)
  let s = line.trim().replace(/^[+~-]\s/, '')
  const track = /^(MidiTrack|AudioTrack|GroupTrack|ReturnTrack) "(.*)" \(id \d+\)$/.exec(s)
  if (track) return `${track[2]} (${TRACK_KIND[track[1]]})`
  const dB = (x: string) => x.replace(/([+-]?\d+(?:\.\d+)?) dB/g, (_, n: string) => `${Number(n) === 0 ? 0 : String(Number(n)).replace('-', '−')} dB`)
  s = s.replace(/ -> /g, ' → ')
  let m: RegExpExecArray | null
  if ((m = /^tempo: (\S+) → (\S+)$/.exec(s))) return `Tempo ${Number(m[1])} → ${Number(m[2])} BPM`
  if ((m = /^mixer (.*)$/.exec(s))) return cap(dB(m[1]))
  if ((m = /^device (.*): (?:exposed )?params (.*)$/.exec(s))) {
    const more = m[2].endsWith(' ...')
    const names = m[2].replace(/ \.\.\.$/, '').split(', ').map(words)
    return `${deviceName(m[1])}: ${some(names, more)} changed`
  }
  if ((m = /^device (.*): plugin state changed \(opaque\)$/.exec(s))) return `${deviceName(m[1])}: changed inside the plug-in`
  if ((m = /^device (.*): values (.*)$/.exec(s))) return `${deviceName(m[1])}: ${m[2]}`
  if ((m = /^device (.*): preset (.*)$/.exec(s))) return `${deviceName(m[1])}: preset ${m[2]}`
  if ((m = /^device (.*): (\d+) internal value\(s\) changed$/.exec(s))) return `${deviceName(m[1])}: ${m[2]} setting${m[2] === '1' ? '' : 's'} changed`
  if ((m = /^device (.*): (.*)$/.exec(s))) return `${deviceName(m[1])}: ${m[2]}`
  if ((m = /^device (.*)$/.exec(s))) return `${deviceName(m[1])} ${kind === 'add' ? 'added' : kind === 'del' ? 'removed' : 'changed'}`
  if ((m = /^devices reordered: (.*) → (.*)$/.exec(s))) {
    const list = (x: string) => x.split(' | ').map(deviceName).join(', ')
    return `Devices in a new order: ${list(m[1])} → ${list(m[2])}`
  }
  if ((m = /^(\d+) samples moved(.*) \(same sound\): (.*)$/.exec(s))) return `${m[1]} samples moved${m[2]} (same sound): ${m[3]}`
  if ((m = /^devices: (.*)$/.exec(s))) return m[1] === '(none)' ? 'No devices' : `Devices: ${formats(m[1])}`
  if ((m = /^clip "(.*)" (\S+) (\S+)-(\S+)$/.exec(s))) return `Clip “${m[1]}” ${kind === 'add' ? 'added' : 'removed'} (${place(m[2])}, beats ${m[3]}–${m[4]})`
  if ((m = /^clip "(.*)" (\S+): (.*) changed$/.exec(s))) {
    const parts = m[3].split(', ').map((p) => CLIP_PART[p] ?? (/[A-Z]/.test(p) ? words(p).toLowerCase() : p))
    return `Clip “${m[1]}” (${place(m[2])}): ${parts.join(', ')} changed`
  }
  if ((m = /^clip "(.*)" (\S+): (.*)$/.exec(s))) return `Clip “${m[1]}” (${place(m[2])}): ${m[3]}`
  if ((m = /^(main track )?(?:([+~-]) )?automation (.*)$/.exec(s))) {
    // (the main track's lines carry their own mark: "main track ~ automation Mixer: Tempo")
    const k = m[2] === '+' ? 'add' : m[2] === '-' ? 'del' : m[2] === '~' ? 'mod' : kind
    const what = k === 'add' ? 'added' : k === 'del' ? 'removed' : 'changed'
    const target = m[3].replace(/^Mixer: /, '')
    return `${m[1] ? 'Main track: ' : ''}${m[1] ? 'automation' : 'Automation'} for ${target.toLowerCase() === 'tempo' ? 'tempo' : target} ${what}`
  }
  if ((m = /^renamed: (.*)$/.exec(s))) return `Renamed ${quoted(m[1])}`
  if (/^group: /.test(s)) return 'Moved to another group'
  if (s === 'other changes') return 'Other settings changed'
  if ((m = /^(\w+) changed$/.exec(s)) && SECTION_NAME[m[1]]) return `${SECTION_NAME[m[1]]} changed`
  return cap(formats(quoted(s)))
}
