import { fireEvent, render, screen } from '@testing-library/svelte'
import { afterEach, describe, expect, it, vi } from 'vitest'
import ChangesView from './ChangesView.svelte'
import HistoryView from './HistoryView.svelte'
import TodoList from './TodoList.svelte'
import VersionLabels from './VersionLabels.svelte'
import { api } from './api'
import { app } from './state.svelte'
import type { Status, Version } from './types'

const tick = () => new Promise(r => setTimeout(r, 0))

const v = (id: string, extra: Partial<Version> = {}): Version =>
  ({ id: id.padEnd(64, '0'), time: '2026-12-20T10:00:00Z', author: 'Sam', message: `Take ${id}`, parents: [], ...extra })

afterEach(() => {
  vi.restoreAllMocks()
  app.status = null
  app.project = ''
  app.versions = []
  app.allVersions = []
})

/** app.act runs the action, as it does, without reading the project again. */
function acting() {
  return vi.spyOn(app, 'act').mockImplementation(async (_what, fn) => fn() as never)
}

describe('VersionLabels', () => {
  it('adds a suggested tag, your own, and takes one off', async () => {
    app.project = '/p'
    acting()
    const tag = vi.spyOn(api, 'tag').mockResolvedValue({ version: 'a' } as never)
    const ver = v('a', { tags: ['Demo'] })
    render(VersionLabels, { version: ver, suggested: ['Demo', 'Mix', 'Master'] })
    await fireEvent.click(screen.getByRole('button', { name: '+ Tag' }))
    expect(screen.queryByRole('button', { name: '+ Demo' })).toBeNull() // (it has that one)
    await fireEvent.click(screen.getByRole('button', { name: '+ Master' }))
    expect(tag).toHaveBeenLastCalledWith('/p', ver.id, 'Master', false)
    await fireEvent.click(screen.getByRole('button', { name: '+ Tag' }))
    await fireEvent.input(screen.getByRole('textbox', { name: 'Your own tag' }), { target: { value: ' mix v3 ' } })
    await fireEvent.click(screen.getByRole('button', { name: 'Tag' }))
    expect(tag).toHaveBeenLastCalledWith('/p', ver.id, 'mix v3', false)
    await fireEvent.click(screen.getByRole('button', { name: 'Remove the tag Demo' }))
    expect(tag).toHaveBeenLastCalledWith('/p', ver.id, 'Demo', true)
  })

  it('edits the note', async () => {
    app.project = '/p'
    acting()
    const setNote = vi.spyOn(api, 'setNote').mockResolvedValue({ version: 'a' } as never)
    const ver = v('a', { note: 'kick too loud' })
    render(VersionLabels, { version: ver, part: 'notes' })
    expect(screen.getByText('kick too loud')).toBeTruthy()
    await fireEvent.click(screen.getByRole('button', { name: 'Edit note' }))
    await fireEvent.input(screen.getByRole('textbox', { name: 'Notes on this version' }), { target: { value: 'kick fixed' } })
    await fireEvent.click(screen.getByRole('button', { name: 'Save note' }))
    await tick()
    expect(setNote).toHaveBeenCalledWith('/p', ver.id, 'kick fixed')
  })
})

describe('TodoList', () => {
  it('ticks, removes and adds, by the numbers the engine counts', async () => {
    app.project = '/p'
    acting()
    const todo = vi.spyOn(api, 'todo').mockResolvedValue({ version: 'a' } as never)
    render(TodoList, { version: 'a', todos: [{ text: 'bridge', done: true }, { text: 'low end', done: false }], openOnly: true })
    expect(screen.queryByText('bridge')).toBeNull() // (done: left out)
    await fireEvent.click(screen.getByRole('checkbox', { name: 'low end' }))
    expect(todo).toHaveBeenLastCalledWith('/p', 'a', 'done', '2')
    await fireEvent.click(screen.getByRole('button', { name: 'Remove the to-do “low end”' }))
    expect(todo).toHaveBeenLastCalledWith('/p', 'a', 'remove', '2')
    await fireEvent.input(screen.getByRole('textbox', { name: 'New to-do' }), { target: { value: 'vocals' } })
    await fireEvent.click(screen.getByRole('button', { name: 'Add' }))
    expect(todo).toHaveBeenLastCalledWith('/p', 'a', 'add', 'vocals')
  })
})

describe('HistoryView', () => {
  it('shows milestones and open to-dos, and can show only the milestones', async () => {
    app.project = '/p'
    vi.spyOn(api, 'tags').mockResolvedValue({ tags: [], suggested: ['Master'] })
    app.versions = [
      v('b', { parents: ['a'.padEnd(64, '0')], tags: ['Master'], todos: [{ text: 'x', done: false }] }),
      v('a'),
    ]
    render(HistoryView)
    expect(screen.getByText('Master')).toBeTruthy()
    expect(screen.getByTitle('Open to-dos').textContent).toMatch(/1/)
    expect(screen.getByText('Take a')).toBeTruthy()
    await fireEvent.click(screen.getByRole('button', { name: 'Milestones only' }))
    expect(screen.queryByText('Take a')).toBeNull()
    expect(screen.getByText('Take b')).toBeTruthy()
  })
})

describe('ChangesView', () => {
  it('shows the open to-dos of the version you’re on', async () => {
    app.project = '/p'
    const here = v('a', { todos: [{ text: 'new bridge', done: false }, { text: 'old', done: true }] })
    app.versions = [here]
    app.status = { project: 'Song', branch: 'main', version: here.id, on_older_version: false, changes: [] } as unknown as Status
    render(ChangesView)
    expect(screen.getByText('new bridge')).toBeTruthy()
    expect(screen.queryByText('old')).toBeNull()
  })

  it('saves with what to try next', async () => {
    app.project = '/p'
    app.status = { project: 'Song', branch: 'main', version: '', on_older_version: false,
      changes: [{ path: 'Song.als', status: 'modified' }] } as unknown as Status
    acting()
    const commit = vi.spyOn(api, 'commit').mockResolvedValue({ saved: { id: 'x'.repeat(64) } } as never)
    render(ChangesView)
    await fireEvent.input(screen.getByLabelText('What changed'), { target: { value: 'Drums' } })
    await fireEvent.input(screen.getByLabelText('What to try next'), { target: { value: 'vocals' } })
    await fireEvent.click(screen.getByRole('button', { name: 'Save version' }))
    expect(commit).toHaveBeenCalledWith('/p', 'Drums', '', [], 'vocals')
  })
})
