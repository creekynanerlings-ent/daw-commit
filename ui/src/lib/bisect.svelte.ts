// Find when it broke: between a version where the song sounded right and
// one where it's wrong, go to the version halfway, ask, and halve what's
// left, until one version is left: the one that broke it. Each step goes to
// a version as Go to this version does (Live reopens the set if it's open).

import { api } from './api'
import { AppState, app } from './state.svelte'
import type { BisectSaved, Version } from './types'

export type Answer = 'fine' | 'wrong' | 'skip'


/** The search itself, without the going: indices into a list, newest first. */
export class Search {
  list: Version[]
  bad = 0 // the newest version known wrong
  good: number // the newest version known fine (older than bad)
  skipped = new Set<string>()

  constructor(list: Version[]) {
    this.list = list
    this.good = list.length - 1
  }

  /** The version to try next (null: done). The one nearest halfway that isn't skipped. */
  next(): Version | null {
    const mid = (this.bad + this.good) / 2
    let best = -1
    for (let i = this.bad + 1; i < this.good; i++) {
      if (this.skipped.has(this.list[i].id)) continue
      if (best < 0 || Math.abs(i - mid) < Math.abs(best - mid)) best = i
    }
    return best < 0 ? null : this.list[best]
  }

  answer(v: Version, a: Answer): void {
    const i = this.list.findIndex(x => x.id === v.id)
    if (i <= this.bad || i >= this.good) return
    if (a === 'fine') this.good = i
    else if (a === 'wrong') this.bad = i
    else this.skipped.add(v.id)
  }

  save(at: Version | null, broke: Version | null): BisectSaved {
    return { list: this.list, bad: this.bad, good: this.good, skipped: [...this.skipped], at: at?.id ?? null,
      broke: broke?.id ?? null }
  }

  static load(s: BisectSaved): Search | null {
    if (!Array.isArray(s?.list) || !s.list.length || !(s.bad >= 0 && s.good < s.list.length && s.bad < s.good)) return null
    const r = new Search(s.list)
    r.bad = s.bad
    r.good = s.good
    r.skipped = new Set(s.skipped ?? [])
    return r
  }

  /** About how many more checks it takes. */
  left(): number {
    const n = this.list.slice(this.bad + 1, this.good).filter(v => !this.skipped.has(v.id)).length
    return n ? Math.ceil(Math.log2(n + 1)) : 0
  }
}

class Bisecting {
  search = $state<Search | null>(null)
  at = $state<Version | null>(null) // the version being checked
  done = $state<{ broke: Version; unsure: Version[] } | null>(null)
  step = $state(0) // (the bar redraws on each answer)

  get active(): boolean {
    return !!this.search
  }

  /** Starts between a fine version and a wrong one (wrong newer), on this branch's versions. */
  async start(fine: Version, wrong: Version): Promise<void> {
    const vs = app.versions
    const a = vs.findIndex(v => v.id === wrong.id), b = vs.findIndex(v => v.id === fine.id) // (by id: the list is a state proxy)
    if (a < 0 || b < 0 || a >= b) return
    this.search = new Search(vs.slice(a, b + 1))
    this.done = null
    this.project = app.project
    await this.go()
  }

  project = '' // the song it runs in

  /** Picks up a search the engine kept: the window started again when Live
   * reopened the set at the version being checked. */
  async resume(project: string): Promise<void> {
    if (this.search && this.project === project) return
    const saved = await api.bisect(project).catch(() => null)
    if (project !== app.project) return
    const s = saved ? Search.load(saved) : null
    if (!s) {
      this.search = null
      this.at = null
      this.done = null
      return
    }
    this.project = project
    this.search = s
    const byId = (id: string | null) => s.list.find(v => v.id === id) ?? null
    const broke = byId(saved!.broke)
    this.done = broke ? { broke, unsure: s.list.slice(s.bad + 1, s.good).filter(x => s.skipped.has(x.id)) } : null
    this.at = broke ? null : byId(saved!.at)
    this.step++
  }

  private keep(): Promise<unknown> {
    const s = this.search
    return api.saveBisect(this.project, s ? s.save(this.at, this.done?.broke ?? null) : null).catch(() => undefined)
  }

  async answer(a: Answer): Promise<void> {
    if (!this.search || !this.at) return
    this.search.answer(this.at, a)
    this.step++
    await this.go()
  }

  async go(): Promise<void> {
    const s = this.search
    if (!s) return
    const v = s.next()
    if (!v) {
      const unsure = s.list.slice(s.bad + 1, s.good).filter(x => s.skipped.has(x.id))
      this.done = { broke: s.list[s.bad], unsure }
      this.at = null
      await this.keep()
      return
    }
    this.at = v
    await this.keep() // (before going: the window may not outlive the step)
    await app.act('Going to the next version to check', () => api.goto(app.project, v.id), m => AppState.moveNote(m),
      { action: 'goto', body: { ref: v.id } }).catch(() => undefined)
  }

  /** Ends the search, back on the latest version. */
  async stop(): Promise<void> {
    this.search = null
    this.at = null
    this.done = null
    // The engine forgets the search before going back, or a window that
    // starts again with the set would pick the old search up.
    await this.keep()
    if (app.status?.on_older_version)
      await app.act('Going back', () => api.goto(app.project, 'latest'), () => 'Back on the latest version',
        { action: 'goto', body: { ref: 'latest' } }).catch(() => undefined)
  }
}

export const bisecting = new Bisecting()
