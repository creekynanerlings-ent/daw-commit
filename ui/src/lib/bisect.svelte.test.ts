import { fireEvent, render, screen } from '@testing-library/svelte'
import { afterEach, describe, expect, it, vi } from 'vitest'
import BisectBar from './BisectBar.svelte'
import { api } from './api'
import { Search, bisecting } from './bisect.svelte'
import { app } from './state.svelte'
import type { Version } from './types'

// what a control says in the help line at the window's foot (hint.svelte.ts)
const help = (t: RegExp) => [...document.querySelectorAll('[aria-description]')].find(e => t.test(e.getAttribute('aria-description') ?? ''))

const v = (n: number): Version =>
  ({ id: String(n).repeat(64).slice(0, 64), parents: [], message: `Take ${n}`, author: 'Sam', time: '2026-12-20T15:05:00Z', made_on: 'main' }) as Version

// Newest first: take 9 (wrong) ... take 1 (fine). It broke in take 6.
const list = [9, 8, 7, 6, 5, 4, 3, 2, 1].map(v)
const brokeAt = 6
const truth = (x: Version) => (Number(x.message.split(' ')[1]) >= brokeAt ? 'wrong' : 'fine')

afterEach(() => {
  vi.restoreAllMocks()
  bisecting.search = null
  bisecting.at = null
  bisecting.done = null
  bisecting.project = ''
  app.versions = []
  app.handoff = null
  app.asking = null
})

describe('Find when it broke', () => {
  it('halves what’s left each time and finds the version that broke it', () => {
    const s = new Search(list)
    let checks = 0
    for (let x = s.next(); x; x = s.next()) {
      s.answer(x, truth(x))
      checks++
    }
    expect(s.list[s.bad].message).toBe('Take 6')
    expect(checks).toBeLessThanOrEqual(3)
  })

  it('goes around a version you can’t tell on', () => {
    const s = new Search(list)
    const first = s.next()!
    s.answer(first, 'skip')
    const second = s.next()!
    expect(second.id).not.toBe(first.id)
    for (let x: Version | null = second; x; x = s.next()) s.answer(x, truth(x))
    expect(s.list[s.bad].message).toBe('Take 6')
  })

  it('asks in the window, goes to each version, and ends on the one that broke it', async () => {
    app.project = '/p'
    app.versions = list
    const goto = vi.spyOn(api, 'goto').mockResolvedValue({} as never)
    const kept = vi.spyOn(api, 'saveBisect').mockResolvedValue(null)
    vi.spyOn(app, 'act').mockImplementation(async (_w: string, fn: () => Promise<unknown>) => fn() as never)
    render(BisectBar)
    await bisecting.start(list[8], list[0])
    expect(goto).toHaveBeenCalledWith('/p', bisecting.at!.id)
    while (bisecting.at) {
      const answer = truth(bisecting.at) === 'fine' ? "It's fine here" : "It's wrong here"
      await fireEvent.click(await screen.findByRole('button', { name: answer }))
    }
    expect(await screen.findByText(/It broke in “Take 6”/)).toBeTruthy()
    expect(screen.getByRole('button', { name: 'See what it changed' })).toBeTruthy()
    // (each step told the engine first: the window may not outlive it)
    expect(kept.mock.calls[kept.mock.calls.length - 1][1]).toMatchObject({ broke: list[3].id, at: null })
  })

  it('keeps going in a new window: Live reopened the set at the version being checked', async () => {
    app.project = '/p'
    const s = new Search(list)
    s.answer(list[4], 'fine')
    vi.spyOn(api, 'bisect').mockResolvedValue(s.save(list[2], null))
    vi.spyOn(api, 'saveBisect').mockResolvedValue(null)
    render(BisectBar)
    await bisecting.resume('/p')
    expect(await screen.findByText(/“Take 7”: is it fine here\?/)).toBeTruthy()
    expect(bisecting.search!.good).toBe(4)
    expect(screen.getByRole('button', { name: "It's fine here" })).toBeTruthy()
  })

  it('says so when Live kept the song open, and offers to try again', async () => {
    app.project = '/p'
    bisecting.search = new Search(list)
    bisecting.at = list[4]
    app.status = { project: '/p', branch: 'main', version: list[0].id, on_older_version: false, changes: [] }
    const goto = vi.spyOn(api, 'goto').mockResolvedValue({} as never)
    vi.spyOn(api, 'saveBisect').mockResolvedValue(null)
    vi.spyOn(app, 'act').mockImplementation(async (_w: string, fn: () => Promise<unknown>) => fn() as never)
    render(BisectBar)
    expect(await screen.findByText(/isn't at “Take 5” yet/)).toBeTruthy()
    expect(help(/Live kept the song open/)).toBeTruthy()
    expect(screen.queryByRole('button', { name: "It's fine here" })).toBeNull()
    await fireEvent.click(screen.getByRole('button', { name: 'Try again' }))
    expect(goto).toHaveBeenCalledWith('/p', list[4].id)
    app.status = null
  })

  it('a new window with no search kept shows nothing', async () => {
    app.project = '/p'
    vi.spyOn(api, 'bisect').mockResolvedValue(null)
    await bisecting.resume('/p')
    expect(bisecting.active).toBe(false)
  })

  it('waits for Live to open the version before asking about it', async () => {
    app.project = '/p'
    bisecting.search = new Search(list)
    bisecting.at = list[4]
    app.handoff = { action: 'goto', state: 'closing', set: 'Song.als', message: '', ok: false, result: null }
    render(BisectBar)
    expect(await screen.findByText(/Opening “Take 5” in Live…/)).toBeTruthy()
    expect(screen.queryByRole('button', { name: "It's fine here" })).toBeNull()
  })
})
