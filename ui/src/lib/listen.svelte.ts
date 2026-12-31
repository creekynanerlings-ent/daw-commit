// What's open in the History tab's player: up to two audio files, from one
// version or two, so they can be compared (A/B) at the same point.

import { api, ApiError } from './api'

export interface Clip {
  key: string // version id + path
  version: string
  path: string
  label: string // the version, for people
  url: string // an object URL of the file's bytes
  peaks: number[] | null // the waveform, 0..1 per slice (null: not worked out, or can't be)
}

export const MAX_CLIPS = 2
const SLICES = 240

class Listening {
  clips = $state<Clip[]>([])
  on = $state(0) // the clip that plays
  loading = $state('') // the key being fetched
  error = $state('')

  /** Opens a version's audio file in the player (as A, or B next to the one open). */
  async add(version: string, label: string, path: string, project: string): Promise<void> {
    const key = `${version}:${path}`
    const have = this.clips.findIndex(c => c.key === key)
    if (have >= 0) {
      this.on = have
      return
    }
    this.loading = key
    this.error = ''
    try {
      const blob = await api.audio(project, version, path)
      const clip: Clip = { key, version, path, label, url: URL.createObjectURL(blob), peaks: null }
      if (this.clips.length >= MAX_CLIPS) this.drop(0)
      this.clips = [...this.clips, clip]
      this.on = this.clips.length - 1
      void waveform(blob).then(p => { const c = this.clips.find(x => x.key === key); if (c) c.peaks = p })
    } catch (e) {
      this.error = (e as ApiError).message || 'The file couldn’t be opened'
    } finally {
      this.loading = ''
    }
  }

  drop(i: number): void {
    const c = this.clips[i]
    if (!c) return
    URL.revokeObjectURL(c.url)
    this.clips = this.clips.filter((_, j) => j !== i)
    this.on = Math.min(this.on, Math.max(0, this.clips.length - 1))
  }

  clear(): void {
    while (this.clips.length) this.drop(0)
    this.error = ''
  }
}

/** The loudest point in each of SLICES equal slices of time, 0..1 (null when the window can't decode it). */
export async function waveform(blob: Blob): Promise<number[] | null> {
  const Ctx = (globalThis as unknown as { AudioContext?: typeof AudioContext; webkitAudioContext?: typeof AudioContext })
  const C = Ctx.AudioContext ?? Ctx.webkitAudioContext
  if (!C) return null
  try {
    const ctx = new C()
    const buf = await ctx.decodeAudioData(await blob.arrayBuffer())
    void ctx.close?.()
    return peaksOf(Array.from({ length: buf.numberOfChannels }, (_, i) => buf.getChannelData(i)), SLICES)
  } catch {
    return null
  }
}

/** For each of n slices, the largest absolute sample over every channel. */
export function peaksOf(channels: Float32Array[], n: number): number[] {
  const len = channels[0]?.length ?? 0
  const out = new Array<number>(n).fill(0)
  if (!len) return out
  for (const ch of channels) {
    for (let s = 0; s < n; s++) {
      const a = Math.floor((s * len) / n), b = Math.max(a + 1, Math.floor(((s + 1) * len) / n))
      let m = out[s]
      for (let i = a; i < b && i < len; i++) {
        const v = ch[i] < 0 ? -ch[i] : ch[i]
        if (v > m) m = v
      }
      out[s] = Math.min(1, m)
    }
  }
  return out
}

export const listening = new Listening()
