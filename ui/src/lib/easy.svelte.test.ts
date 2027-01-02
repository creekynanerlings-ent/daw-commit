// The window for someone new to versions: the song before its files, one
// button to start, and counts only where there's something to do.
import { fireEvent, render, screen } from '@testing-library/svelte'
import { afterEach, describe, expect, it, vi } from 'vitest'
import ChangesView from './ChangesView.svelte'
import ProjectMain from './ProjectMain.svelte'
import { api } from './api'
import { app } from './state.svelte'
import type { Branch, Status, Version } from './types'

const ver = (id: string, parents: string[] = []): Version =>
  ({ id: id.repeat(64).slice(0, 64), parents, message: `Take ${id}`, author: 'Sam', time: '2026-12-20T10:00:00Z' }) as Version

afterEach(() => {
  vi.restoreAllMocks()
  app.status = null
  app.versions = []
  app.branches = []
})

describe('Changes', () => {
  it('says what changed in the song first, with the files folded under it', () => {
    app.versions = [ver('a')]
    app.status = { project: 'Song', branch: 'main', version: ver('a').id, on_older_version: false,
      changes: [{ path: 'Song.als', status: 'modified', set_changes: ['~ AudioTrack "Bass" (id 3)', '    ~ volume: -6 dB -> -3 dB'] },
        { path: 'Samples/Kick.wav', status: 'added' }, { path: 'notes.txt', status: 'modified' }] } as unknown as Status
    render(ChangesView)
    expect(screen.getByText(/Bass/)).toBeTruthy()
    expect(screen.getByText('New sample')).toBeTruthy()
    const files = screen.getByText('3 files').closest('details')!
    expect(files.open).toBe(false) // (the files are there, folded)
  })

  it('shows the files themselves when nothing in the song changed', () => {
    app.versions = [ver('a')]
    app.status = { project: 'Song', branch: 'main', version: ver('a').id, on_older_version: false,
      changes: [{ path: 'notes.txt', status: 'modified' }] } as unknown as Status
    render(ChangesView)
    expect(screen.getByText('notes.txt')).toBeTruthy()
    expect(screen.queryByText('1 file')).toBeNull()
  })

  it('starts a new song with one button, then says what comes next', async () => {
    app.project = '/p'
    app.status = { project: 'Song', branch: 'main', version: '', on_older_version: false,
      changes: [{ path: 'Song.als', status: 'untracked' }] } as unknown as Status
    vi.spyOn(app, 'act').mockImplementation(async (_w, fn) => fn() as never)
    const commit = vi.spyOn(api, 'commit').mockResolvedValue({ saved: { id: 'x'.repeat(64) } } as never)
    render(ChangesView)
    expect(screen.queryByLabelText('What changed')).toBeNull()
    await fireEvent.click(screen.getByRole('button', { name: 'Save first version' }))
    expect(commit).toHaveBeenCalledWith('/p', 'First version', '', [], '')
    app.status = { ...app.status!, version: 'x'.repeat(64), changes: [] } // (as the refresh after it gives)
    app.versions = [ver('x')]
    expect(await screen.findByText(/press ⌘S, and it shows up here/)).toBeTruthy()
    expect(screen.queryByText(/to see changes here/)).toBeNull() // (said once, not twice)
  })
})

describe('the tabs', () => {
  it('count branches only when one has something new to bring in', () => {
    const a = ver('a'), b = ver('b', [a.id])
    app.versions = [b, a]
    app.status = { project: 'Song', branch: 'main', version: b.id, on_older_version: false, changes: [] } as unknown as Status
    app.branches = [{ key: 'main', name: 'main', head: b.id, current: true },
      { key: 'idea/x', name: 'idea/x', head: a.id, current: false }] as Branch[]
    const { unmount } = render(ProjectMain)
    expect(screen.getByRole('tab', { name: /^Branches/ }).textContent?.trim()).toBe('Branches') // (idea/x has nothing main lacks)
    unmount()
    const c = ver('c', [a.id])
    app.versions = [c, b, a]
    app.branches = [app.branches[0], { key: 'idea/x', name: 'idea/x', head: c.id, current: false }] as Branch[]
    render(ProjectMain)
    expect(screen.getByRole('tab', { name: /^Branches/ }).textContent).toMatch(/1/)
  })
})
