import { fireEvent, render, screen, waitFor } from '@testing-library/svelte'
import { afterEach, describe, expect, it, vi } from 'vitest'
import ChangesView from './ChangesView.svelte'
import HistoryView from './HistoryView.svelte'
import TaskList from './TaskList.svelte'
import VersionLabels from './VersionLabels.svelte'
import { api } from './api'
import { app } from './state.svelte'
import type { Status, Task, Version } from './types'

const tick = () => new Promise(r => setTimeout(r, 0))

const v = (id: string, extra: Partial<Version> = {}): Version =>
  ({ id: id.padEnd(64, '0'), time: '2026-12-20T10:00:00Z', author: 'Sam', message: `Take ${id}`, parents: [], ...extra })

afterEach(() => {
  vi.restoreAllMocks()
  app.status = null
  app.project = ''
  app.versions = []
  app.allVersions = []
  app.tasks = []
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
    app.milestones = ['Demo', 'Mix', 'Master'].map(name => ({ name, color: '#a678ff' }))
    vi.spyOn(api, 'changeList').mockResolvedValue({ milestones: app.milestones })
    render(VersionLabels, { version: ver })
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

const task = (id: string, text: string, done = false): Task => ({ id, text, done })

describe('TaskList', () => {
  const answer = (tasks: Task[]) => ({ tasks, task: tasks[0] ?? null })

  it('ticks with Undo, renames, removes with Undo and adds, by id; done ones fold away', async () => {
    app.project = '/p'
    const call = vi.spyOn(api, 'task').mockImplementation(async () => answer(app.tasks))
    vi.spyOn(app, 'loadProjects').mockResolvedValue(undefined)
    app.tasks = [task('t-1', 'bridge', true), task('t-2', 'low end')]
    render(TaskList, { tasks: app.tasks })
    expect(screen.queryByText('bridge')).toBeNull() // (done: folded away)
    await fireEvent.click(screen.getByRole('checkbox', { name: 'low end' }))
    await tick()
    expect(call).toHaveBeenLastCalledWith('/p', 'done', 't-2', '', '')
    expect(app.toasts[app.toasts.length - 1]?.text).toBe('Done: low end')
    app.toasts[app.toasts.length - 1]?.action?.run() // Undo
    await tick()
    expect(call).toHaveBeenLastCalledWith('/p', 'undo', 't-2', '', '')
    app.tasks = [task('t-1', 'bridge', true), task('t-2', 'low end')]
    await tick()
    await fireEvent.click(screen.getByRole('button', { name: 'Rename the task “low end”' }))
    await fireEvent.input(screen.getByRole('textbox', { name: 'Rename the task “low end”' }), { target: { value: 'low end on headphones' } })
    await fireEvent.click(screen.getByRole('button', { name: 'Save' }))
    await tick()
    expect(call).toHaveBeenLastCalledWith('/p', 'edit', 't-2', 'low end on headphones', '')
    await fireEvent.input(screen.getByRole('textbox', { name: 'New task' }), { target: { value: 'vocals' } })
    await fireEvent.click(screen.getByRole('button', { name: 'Add' }))
    await tick()
    expect(call).toHaveBeenLastCalledWith('/p', 'add', 'vocals', '', '')
    app.tasks = [task('t-1', 'bridge', true), task('t-2', 'low end')]
    await tick()
    await fireEvent.click(screen.getByRole('button', { name: 'Show 1 done' }))
    await fireEvent.click(screen.getByRole('checkbox', { name: 'bridge' }))
    await tick()
    expect(call).toHaveBeenLastCalledWith('/p', 'undo', 't-1', '', '')
    app.toasts = []
  })

  it('removes with Undo: it comes back in its place, with its stage', async () => {
    app.project = '/p'
    vi.spyOn(app, 'loadProjects').mockResolvedValue(undefined)
    const call = vi.spyOn(api, 'task').mockImplementation(async (_p, op) =>
      answer(op === 'add' ? [task('t-9', 'low end'), ...app.tasks] : app.tasks))
    app.tasks = [task('t-1', 'vocals'), { ...task('t-2', 'low end'), stage: 'Mixing' }]
    render(TaskList, { tasks: app.tasks })
    await fireEvent.click(screen.getByRole('button', { name: 'Remove the task “low end”' }))
    await tick()
    expect(call).toHaveBeenLastCalledWith('/p', 'remove', 't-2', '', '')
    await app.toasts[app.toasts.length - 1]?.action?.run()
    await tick()
    expect(call.mock.calls.slice(-2)).toEqual([['/p', 'add', 'low end', '', 'Mixing'], ['/p', 'move', 't-9', '2', '']])
    app.toasts = []
  })

  it('gives a task a stage, filters by stage, and moves a task with Alt+↓', async () => {
    app.project = '/p'
    vi.spyOn(app, 'loadProjects').mockResolvedValue(undefined)
    const call = vi.spyOn(api, 'task').mockImplementation(async () => answer(app.tasks))
    app.tasks = [task('t-1', 'vocals'), { ...task('t-2', 'low end'), stage: 'Mixing' }]
    const { rerender } = render(TaskList, { tasks: app.tasks })
    await fireEvent.change(screen.getByRole('combobox', { name: 'Stage of “vocals”' }), { target: { value: 'Recording' } })
    await tick()
    expect(call).toHaveBeenLastCalledWith('/p', 'stage', 't-1', 'Recording', '')
    await rerender({ tasks: app.tasks })
    expect(screen.getByRole('radio', { name: /Recording/ })).toBeTruthy()
    await fireEvent.click(screen.getByRole('radio', { name: /Mixing/ }))
    await waitFor(() => expect(screen.queryByText('vocals')).toBeNull()) // (it fades out)
    await fireEvent.click(screen.getByRole('radio', { name: /All/ }))
    await fireEvent.keyDown(screen.getByRole('checkbox', { name: 'vocals' }), { key: 'ArrowDown', altKey: true })
    await tick()
    expect(call).toHaveBeenLastCalledWith('/p', 'move', 't-1', '2', '')
  })

  it('says what tasks are for when there are none', () => {
    render(TaskList, { tasks: [] })
    expect(screen.getByText('No tasks yet')).toBeTruthy()
    expect(screen.getByText(/same on every branch and version/)).toBeTruthy()
  })
})

describe('HistoryView', () => {
  it('shows milestones and the tasks ticked in a version, and can show only the milestones', async () => {
    app.project = '/p'
    vi.spyOn(api, 'tags').mockResolvedValue({ tags: [], suggested: ['Master'] })
    app.versions = [
      v('b', { parents: ['a'.padEnd(64, '0')], tags: ['Master'], tasks_done: ['new bridge'] }),
      v('a'),
    ]
    render(HistoryView)
    expect(screen.getByText('Master')).toBeTruthy()
    expect(screen.getByTitle('Tasks ticked off in this version').textContent).toMatch(/1/)
    expect(screen.getByText('Take a')).toBeTruthy()
    await fireEvent.click(screen.getByRole('button', { name: 'Milestones only' }))
    expect(screen.queryByText('Take a')).toBeNull()
    expect(screen.getByText('Take b')).toBeTruthy()
  })
})

describe('ChangesView', () => {
  it('shows the song’s open tasks, whichever version you’re on', async () => {
    app.project = '/p'
    app.versions = [v('a')]
    app.tasks = [task('t-1', 'new bridge'), task('t-2', 'old', true)]
    app.status = { project: 'Song', branch: 'idea', version: v('a').id, on_older_version: false, changes: [] } as unknown as Status
    render(ChangesView)
    expect(screen.getByText(/1 task to do on this song/)).toBeTruthy()
    await fireEvent.click(screen.getByRole('button', { name: 'See tasks' }))
    expect(app.tab).toBe('tasks')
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
