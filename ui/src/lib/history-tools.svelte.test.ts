import { fireEvent, render, screen } from '@testing-library/svelte'
import { afterEach, describe, expect, it, vi } from 'vitest'
import HistoryView from './HistoryView.svelte'
import Sidebar from './Sidebar.svelte'
import { api } from './api'
import { app } from './state.svelte'
import type { Project, Version } from './types'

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
    await fireEvent.click(screen.getByRole('button', { name: '★ Starred' }))
    expect(screen.queryByText('Take a')).toBeNull()
    expect(screen.getByText('Take b')).toBeTruthy()
  })

  it('leaves hidden versions out until “Show hidden”', async () => {
    history([v('b'), v('a', { hidden: true })])
    expect(screen.queryByText('Take a')).toBeNull()
    await fireEvent.click(screen.getByRole('button', { name: 'Show hidden (1)' }))
    expect(screen.getByText('Take a')).toBeTruthy()
  })
})

describe('HistoryView: finding a version', () => {
  it('searches through the engine, as you type', async () => {
    const log = vi.spyOn(api, 'log').mockResolvedValue([v('a')])
    history([v('b'), v('a')])
    await fireEvent.input(screen.getByRole('searchbox', { name: 'Search versions' }), { target: { value: 'reese' } })
    await wait(300)
    expect(log).toHaveBeenLastCalledWith('/p', expect.objectContaining({ search: 'reese' }))
    expect(screen.queryByText('Take b')).toBeNull()
    expect(screen.getByText('Take a')).toBeTruthy()
    log.mockResolvedValue([])
    await fireEvent.input(screen.getByRole('searchbox', { name: 'Search versions' }), { target: { value: 'nothing' } })
    await wait(300)
    expect(screen.getByText('No versions match.')).toBeTruthy()
  })

  it('filters by when it was saved', async () => {
    app.now = new Date('2026-12-28T12:00:00Z')
    history([v('new', { time: '2026-12-27T10:00:00Z' }), v('old', { time: '2026-11-01T10:00:00Z' })])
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
    expect(screen.getByTitle('Changes not saved as a version yet')).toBeTruthy()
    await fireEvent.change(screen.getByRole('combobox', { name: 'Order of the projects' }), { target: { value: 'oldest' } })
    expect(names()[0]).toMatch(/^Old idea/)
  })
})
