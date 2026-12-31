import { fireEvent, render, screen } from '@testing-library/svelte'
import { afterEach, describe, expect, it, vi } from 'vitest'
import BisectBar from './BisectBar.svelte'
import { api } from './api'
import { Search, bisecting } from './bisect.svelte'
import { app } from './state.svelte'
import type { Version } from './types'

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
  app.versions = []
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
  })
})
