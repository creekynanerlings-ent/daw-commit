// Find when it broke: between a version where the song sounded right and
// one where it's wrong, go to the version halfway, ask, and halve what's
// left, until one version is left: the one that broke it. Each step goes to
// a version as Go to this version does (Live reopens the set if it's open).

import { api } from './api'
import { AppState, app } from './state.svelte'
import type { Version } from './types'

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
    await this.go()
  }

  async answer(a: Answer): Promise<void> {
    if (!this.search || !this.at) return
    this.search.answer(this.at, a)
    this.step++
    await this.go()
  }

  private async go(): Promise<void> {
    const s = this.search
    if (!s) return
    const v = s.next()
    if (!v) {
      const unsure = s.list.slice(s.bad + 1, s.good).filter(x => s.skipped.has(x.id))
      this.done = { broke: s.list[s.bad], unsure }
      this.at = null
      return
    }
    this.at = v
    await app.act('Going to the next version to check', () => api.goto(app.project, v.id), m => AppState.moveNote(m),
      { action: 'goto', body: { ref: v.id } }).catch(() => undefined)
  }

  /** Ends the search, back on the latest version. */
  async stop(): Promise<void> {
    this.search = null
    this.at = null
    this.done = null
    if (app.status?.on_older_version)
      await app.act('Going back', () => api.goto(app.project, 'latest'), () => 'Back on the latest version',
        { action: 'goto', body: { ref: 'latest' } }).catch(() => undefined)
  }
}

export const bisecting = new Bisecting()
