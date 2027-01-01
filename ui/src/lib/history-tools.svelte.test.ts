import { fireEvent, render, screen } from '@testing-library/svelte'
import { afterEach, describe, expect, it, vi } from 'vitest'
import HistoryView from './HistoryView.svelte'
import Sidebar from './Sidebar.svelte'
import { api } from './api'
import { app } from './state.svelte'
import type { Project, Version } from './types'

// what a control says in the help line at the window's foot (hint.svelte.ts)
const help = (t: RegExp) => [...document.querySelectorAll('[aria-description]')].find(e => t.test(e.getAttribute('aria-description') ?? ''))

const tick = () => new Promise(r => setTimeout(r, 0))
const wait = (ms: number) => new Promise(r => setTimeout(r, ms))

const v = (id: string, extra: Partial<Version> = {}): Version =>
  ({ id: id.padEnd(64, '0'), time: '2026-12-20T10:00:00Z', author: 'Sam', message: `Take ${id}`, parents: [], ...extra })

afterEach(() => {
  vi.restoreAllMocks()
  app.status = null
  app.project = ''
  app.versions = []
  app.allVersions = []
  app.projects = []
  app.now = new Date()
})

function acting() {
  return vi.spyOn(app, 'act').mockImplementation(async (_what, fn) => fn() as never)
}

function history(versions: Version[]) {
  app.project = '/p'
  vi.spyOn(api, 'tags').mockResolvedValue({ tags: [], suggested: [] })
  app.versions = versions
  render(HistoryView)
}

describe('HistoryView: stars and hiding', () => {
  it('stars a version from its row, and shows only the starred', async () => {
    acting()
    const star = vi.spyOn(api, 'star').mockResolvedValue({ version: 'a' } as never)
    history([v('b', { star: true }), v('a')])
    await fireEvent.click(screen.getByRole('button', { name: 'Star “Take a”' }))
    expect(star).toHaveBeenCalledWith('/p', 'a'.padEnd(64, '0'), false)
    await fireEvent.click(screen.getByRole('button', { name: 'Filter' })) // (folded until asked for)
    await fireEvent.click(screen.getByRole('button', { name: '★ Starred' }))
    expect(screen.queryByText('Take a')).toBeNull()
    expect(screen.getByText('Take b')).toBeTruthy()
  })

  it('leaves hidden versions out until “Show hidden”', async () => {
    history([v('b'), v('a', { hidden: true })])
    expect(screen.queryByText('Take a')).toBeNull()
    await fireEvent.click(screen.getByRole('button', { name: 'Filter' })) // (folded until asked for)
    await fireEvent.click(screen.getByRole('button', { name: 'Show hidden (1)' }))
    expect(screen.getByText('Take a')).toBeTruthy()
  })
})

describe('HistoryView: finding a version', () => {
  it('searches through the engine, as you type', async () => {
    const log = vi.spyOn(api, 'history').mockResolvedValue({ versions: [v('a')], unsummarized: 0 })
    history([v('b'), v('a')])
    await fireEvent.input(screen.getByRole('searchbox', { name: 'Search versions' }), { target: { value: 'reese' } })
    await wait(350)
    expect(log).toHaveBeenLastCalledWith('/p', expect.objectContaining({ search: 'reese' }), expect.any(AbortSignal))
    expect(screen.queryByText('Take b')).toBeNull()
    expect(screen.getByText('Take a')).toBeTruthy()
    log.mockResolvedValue({ versions: [], unsummarized: 0 })
    await fireEvent.input(screen.getByRole('searchbox', { name: 'Search versions' }), { target: { value: 'nothing' } })
    await wait(350)
    expect(screen.getByText('No versions match.')).toBeTruthy()
  })

  it('never shows an older search’s answer', async () => {
    let answer: (r: { versions: Version[]; unsummarized: number }) => void = () => {}
    const signals: AbortSignal[] = []
    vi.spyOn(api, 'history').mockImplementation((_p, opts, signal) => {
      signals.push(signal!)
      return opts?.search === 'slow'
        ? new Promise(r => (answer = r))
        : Promise.resolve({ versions: [v('b')], unsummarized: 0 })
    })
    history([v('b'), v('a')])
    const box = screen.getByRole('searchbox', { name: 'Search versions' })
    await fireEvent.input(box, { target: { value: 'slow' } })
    await wait(350)
    expect(screen.getByText('Searching…')).toBeTruthy()
    await fireEvent.input(box, { target: { value: 'fast' } })
    expect(signals[0].aborted).toBe(true)
    await wait(350)
    answer({ versions: [v('a')], unsummarized: 0 }) // (the old one answers late)
    await wait(10)
    expect(screen.getByText('Take b')).toBeTruthy()
    expect(screen.queryByText('Take a')).toBeNull()
  })

  it('says when versions are still being summarized, and searches again', async () => {
    const log = vi.spyOn(api, 'history')
      .mockResolvedValueOnce({ versions: [], unsummarized: 12 })
      .mockResolvedValue({ versions: [v('a')], unsummarized: 0 })
    history([v('b'), v('a')])
    vi.useFakeTimers()
    try {
      await fireEvent.input(screen.getByRole('searchbox', { name: 'Search versions' }), { target: { value: 'reese' } })
      await vi.advanceTimersByTimeAsync(350)
      expect(screen.getByText('Still summarizing 12 versions: more may match.')).toBeTruthy()
      await vi.advanceTimersByTimeAsync(3400)
      expect(log).toHaveBeenCalledTimes(2)
      expect(screen.getByText('Take a')).toBeTruthy()
      expect(screen.queryByText(/Still summarizing/)).toBeNull()
    } finally {
      vi.useRealTimers()
    }
  })

  it('filters by when it was saved', async () => {
    app.now = new Date('2026-12-28T12:00:00Z')
    history([v('new', { time: '2026-12-27T10:00:00Z' }), v('old', { time: '2026-11-01T10:00:00Z' })])
    await fireEvent.click(screen.getByRole('button', { name: 'Filter' })) // (folded until asked for)
    const when = screen.getByRole('combobox', { name: 'When it was saved' })
    await fireEvent.change(when, { target: { value: 'week' } })
    expect(screen.queryByText('Take old')).toBeNull()
    await fireEvent.change(when, { target: { value: 'pick' } })
    await fireEvent.input(screen.getByLabelText('From'), { target: { value: '2026-10-01' } })
    await fireEvent.input(screen.getByLabelText('to'), { target: { value: '2026-11-30' } })
    expect(screen.getByText('Take old')).toBeTruthy()
    expect(screen.queryByText('Take new')).toBeNull()
  })
})

describe('HistoryView: a version in short, and one file back', () => {
  it('picks up summaries the engine works out meanwhile', async () => {
    const b = v('b', { parents: ['a'.padEnd(64, '0')] })
    const log = vi.spyOn(api, 'history').mockResolvedValue({ versions: [{ ...b, summary: 'Bass down 3 dB' }], unsummarized: 0 })
    vi.useFakeTimers()
    try {
      history([b, v('a')])
      expect(screen.queryByText('Bass down 3 dB')).toBeNull()
      await vi.advanceTimersByTimeAsync(4100)
      expect(screen.getByText('Bass down 3 dB')).toBeTruthy()
      await vi.advanceTimersByTimeAsync(8200)
      expect(log).toHaveBeenCalledTimes(1) // (nothing lacking any more: it stops asking)
    } finally {
      vi.useRealTimers()
    }
  })

  it('shows the summary and restores one file, with Undo', async () => {
    const b = v('b', { parents: ['a'.padEnd(64, '0')] })
    vi.spyOn(api, 'show').mockResolvedValue({ version: { ...b, summary: 'Bass down 2 dB' },
      changes: [{ path: 'Song.als', status: 'modified' }, { path: 'old.wav', status: 'deleted' }] } as never)
    vi.spyOn(api, 'diff').mockResolvedValue([])
    acting()
    const restore = vi.spyOn(api, 'restore').mockResolvedValue({ version: b.id, restored: ['Song.als'], can_undo: true })
    const discarded = vi.spyOn(app, 'discarded').mockImplementation(() => {})
    history([b, v('a')])
    await fireEvent.click(screen.getByText('Take b'))
    await tick()
    await tick()
    expect(screen.getAllByText('Bass down 2 dB').length).toBe(2) // (in its row, and in its details)
    const buttons = screen.getAllByRole('button', { name: 'Restore this file' })
    expect(buttons.length).toBe(1) // (not for the file it deleted)
    await fireEvent.click(buttons[0])
    await tick()
    expect(restore).toHaveBeenCalledWith('/p', b.id, ['Song.als'])
    expect(discarded).toHaveBeenCalledWith(expect.stringMatching(/^Restored Song\.als/))
  })
})

describe('Sidebar: where each project is at', () => {
  const p = (name: string, extra: Partial<Project> = {}): Project => ({ path: `/m/${name}`, name, missing: false, ...extra })

  it('shows branch, last save and tag, and sorts', async () => {
    app.now = new Date('2026-12-28T12:00:00Z')
    app.projects = [
      p('Old idea', { branch: 'main', last: { time: '2026-06-01T10:00:00Z', message: 'x' } }),
      p('Midnight Drive', { branch: 'main', last: { time: '2026-12-25T12:00:00Z', message: 'y' }, tag: 'Mix', todos: 2, changes: 1 }),
    ]
    render(Sidebar)
    const names = () => screen.getAllByRole('button').map(b => b.textContent ?? '').filter(t => /Old idea|Midnight/.test(t) && !t.startsWith('×'))
    expect(names()[0]).toMatch(/^Midnight Drive/)
    const line = screen.getByRole('button', { name: /^Midnight Drive/ }).querySelector('.where')?.textContent ?? ''
    expect(line).toMatch(/^main · Dec 25, 2026 · Mix · ☐ 2/)
    expect(help(/^Changes not saved as a version yet/)).toBeTruthy()
    await fireEvent.change(screen.getByRole('combobox', { name: 'Order of the projects' }), { target: { value: 'oldest' } })
    expect(names()[0]).toMatch(/^Old idea/)
  })
})
