import { fireEvent, render, screen, waitFor } from '@testing-library/svelte'
import { afterEach, describe, expect, it, vi } from 'vitest'
import ChangesView from './ChangesView.svelte'
import HistoryView from './HistoryView.svelte'
import ProjectMain from './ProjectMain.svelte'
import TaskList from './TaskList.svelte'
import VersionLabels from './VersionLabels.svelte'
import { api } from './api'
import { app } from './state.svelte'
import type { Status, Task, Version } from './types'

// what a control says in the help line at the window's foot (hint.svelte.ts)
const help = (t: RegExp) => [...document.querySelectorAll('[aria-description]')].find(e => t.test(e.getAttribute('aria-description') ?? ''))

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

const DEFAULTS = app.milestones

describe('VersionLabels', () => {
  it('marks a milestone from the list, adds a tag of any word, and takes them off', async () => {
    app.project = '/p'
    acting()
    const tag = vi.spyOn(api, 'tag').mockResolvedValue({ version: 'a' } as never)
    const ver = v('a', { tags: ['Demo', 'for Sam'] })
    app.milestones = ['Demo', 'Mix', 'Master'].map(name => ({ name, color: '#a678ff' }))
    render(VersionLabels, { version: ver })
    expect(screen.getByText('⚑ Demo')).toBeTruthy() // (a milestone: flagged)
    expect(screen.getByRole('button', { name: 'for Sam: rename it on this version' })).toBeTruthy() // (a tag)
    expect(screen.queryByRole('button', { name: 'Demo: rename it on this version' })).toBeNull() // (renamed in Milestones…)
    await fireEvent.click(screen.getByRole('button', { name: '+ Milestone' }))
    expect(screen.queryByRole('button', { name: '⚑ Demo' })).toBeNull() // (it has that one)
    expect(screen.queryByRole('textbox')).toBeNull() // (milestones come from the list: no typing)
    await fireEvent.click(screen.getByRole('button', { name: '⚑ Master' }))
    expect(tag).toHaveBeenLastCalledWith('/p', ver.id, 'Master', false)
    await fireEvent.click(screen.getByRole('button', { name: '+ Tag' }))
    await fireEvent.input(screen.getByRole('textbox', { name: 'A tag' }), { target: { value: ' mix v3 ' } })
    await fireEvent.click(screen.getByRole('button', { name: 'Tag' }))
    expect(tag).toHaveBeenLastCalledWith('/p', ver.id, 'mix v3', false)
    await fireEvent.click(screen.getByRole('button', { name: 'Remove the milestone Demo' }))
    expect(tag).toHaveBeenLastCalledWith('/p', ver.id, 'Demo', true)
    await fireEvent.click(screen.getByRole('button', { name: 'Remove the tag for Sam' }))
    expect(tag).toHaveBeenLastCalledWith('/p', ver.id, 'for Sam', true)
  })

  it('offers the song\'s tags again, and never adds a tag to the milestones', async () => {
    app.project = '/p'
    acting()
    const tag = vi.spyOn(api, 'tag').mockResolvedValue({ version: 'b' } as never)
    const change = vi.spyOn(api, 'changeList').mockResolvedValue({ milestones: app.milestones })
    app.milestones = [{ name: 'Mix', color: '#a678ff' }]
    app.allVersions = [v('b', { tags: [] }), v('a', { tags: ['mix v3', 'Mix'] })]
    const ver = app.allVersions[0]
    render(VersionLabels, { version: ver })
    expect(app.latestMilestone).toBeNull() // (app.versions: none here)
    await fireEvent.click(screen.getByRole('button', { name: '+ Tag' }))
    expect(screen.queryByRole('button', { name: '+ Mix' })).toBeNull() // (a milestone, not a tag)
    await fireEvent.click(screen.getByRole('button', { name: '+ mix v3' }))
    expect(tag).toHaveBeenLastCalledWith('/p', ver.id, 'mix v3', false)
    expect(change).not.toHaveBeenCalled()
    app.allVersions = []
    app.milestones = DEFAULTS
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
    expect(help(/same on every branch and version/)).toBeTruthy()
  })
})

describe('HistoryView', () => {
  it('shows milestones and the tasks ticked in a version, and can show only the milestones', async () => {
    app.project = '/p'
    vi.spyOn(api, 'tags').mockResolvedValue({ tags: [], suggested: ['Master'] })
    app.milestones = [{ name: 'Master', color: '#a678ff' }]
    app.versions = [
      v('b', { parents: ['a'.padEnd(64, '0')], tags: ['Master'], tasks_done: ['new bridge'] }),
      v('a', { tags: ['rough'] }), // (a tag, not a milestone)
    ]
    render(HistoryView)
    expect(screen.getByText('Master')).toBeTruthy()
    expect(screen.getByText('rough')).toBeTruthy()
    expect(app.latestMilestone?.name).toBe('Master')
    expect(help(/^Tasks ticked off in this version/)?.textContent).toMatch(/1/)
    expect(screen.getByText('Take a')).toBeTruthy()
    await fireEvent.click(screen.getByRole('button', { name: 'Filter' })) // (folded until asked for)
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
    render(ProjectMain)
    expect(screen.getByRole('tab', { name: /^Tasks/ }).textContent).toMatch(/1/) // (the tab says it, once)
  })

  it('saves with what to try next', async () => {
    app.project = '/p'
    app.status = { project: 'Song', branch: 'main', version: 'a'.repeat(64), on_older_version: false,
      changes: [{ path: 'Song.als', status: 'modified' }] } as unknown as Status
    acting()
    const commit = vi.spyOn(api, 'commit').mockResolvedValue({ saved: { id: 'x'.repeat(64) } } as never)
    render(ChangesView)
    await fireEvent.input(screen.getByLabelText('What changed'), { target: { value: 'Drums' } })
    await fireEvent.click(screen.getByRole('button', { name: /Details, next task, milestone/ })) // (folded until asked for)
    await fireEvent.input(screen.getByLabelText('What to try next'), { target: { value: 'vocals' } })
    await fireEvent.click(screen.getByRole('button', { name: 'Save version' }))
    expect(commit).toHaveBeenCalledWith('/p', 'Drums', '', [], 'vocals')
  })

  it('saves and marks the milestone in one step', async () => {
    app.project = '/p'
    app.milestones = DEFAULTS
    app.status = { project: 'Song', branch: 'main', version: 'a'.repeat(64), on_older_version: false,
      changes: [{ path: 'Song.als', status: 'modified' }] } as unknown as Status
    acting()
    const id = 'y'.repeat(64)
    vi.spyOn(api, 'commit').mockResolvedValue({ saved: { id }, to: id } as never)
    const tag = vi.spyOn(api, 'tag').mockResolvedValue({ version: id } as never)
    render(ChangesView)
    await fireEvent.input(screen.getByLabelText('What changed'), { target: { value: 'Final' } })
    await fireEvent.click(screen.getByRole('button', { name: /Details, next task, milestone/ })) // (folded until asked for)
    await fireEvent.click(screen.getByRole('button', { name: '⚑ Master' }))
    await fireEvent.click(screen.getByRole('button', { name: 'Save version' }))
    await waitFor(() => expect(tag).toHaveBeenCalledWith('/p', id, 'Master'))
  })
})

describe('the header', () => {
  it('shows the latest milestone on the way to where you are', async () => {
    const { default: ProjectMain } = await import('./ProjectMain.svelte')
    app.milestones = DEFAULTS
    app.status = { project: 'Song', branch: 'main', version: 'a', on_older_version: false, changes: [] } as unknown as Status
    app.versions = [v('c', { tags: ['rough'] }), v('b', { tags: ['Mix'] }), v('a', { tags: ['Demo'] })]
    render(ProjectMain)
    expect(help(/^The latest milestone on the way to where you are/)?.textContent).toMatch(/⚑ Mix,/)
    app.versions = []
    app.status = null
  })
})
