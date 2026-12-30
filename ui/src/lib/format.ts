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
  if ((m = /^device (.*): params (.*)$/.exec(s))) return `${formats(m[1])}: ${m[2]} changed`
  if ((m = /^device (.*): exposed params (.*)$/.exec(s))) return `${formats(m[1])}: ${m[2]} changed`
  if ((m = /^device (.*): plugin state changed \(opaque\)$/.exec(s))) return `${formats(m[1])}: its sound changed (plug-in settings)`
  if ((m = /^device (.*): (\d+) internal value\(s\) changed$/.exec(s))) return `${formats(m[1])}: ${m[2]} setting${m[2] === '1' ? '' : 's'} changed`
  if ((m = /^device (.*): (.*)$/.exec(s))) return `${formats(m[1])}: ${m[2]}`
  if ((m = /^device (.*)$/.exec(s))) return `${formats(m[1])} ${kind === 'add' ? 'added' : kind === 'del' ? 'removed' : 'changed'}`
  if ((m = /^devices: (.*)$/.exec(s))) return m[1] === '(none)' ? 'No devices' : `Devices: ${formats(m[1])}`
  if ((m = /^clip "(.*)" (\S+) (\S+)-(\S+)$/.exec(s))) return `Clip “${m[1]}” ${kind === 'add' ? 'added' : 'removed'} (${m[2]}, beats ${m[3]}–${m[4]})`
  if ((m = /^clip "(.*)" (\S+): (.*)$/.exec(s))) return `Clip “${m[1]}”: ${m[3]}`
  if ((m = /^(main track )?automation (.*)$/.exec(s))) {
    const what = kind === 'add' ? 'added' : kind === 'del' ? 'removed' : 'changed'
    return `${m[1] ? 'Main track: ' : ''}${m[1] ? 'automation' : 'Automation'} for ${m[2]} ${what}`
  }
  if ((m = /^renamed: (.*)$/.exec(s))) return `Renamed ${quoted(m[1])}`
  if (/^group: /.test(s)) return 'Moved to another group'
  if (s === 'other changes') return 'Other changes'
  return cap(formats(quoted(s)))
}
