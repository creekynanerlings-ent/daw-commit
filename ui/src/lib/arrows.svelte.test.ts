import { fireEvent, render, screen, waitFor } from '@testing-library/svelte'
import { afterEach, describe, expect, it, vi } from 'vitest'
import ConflictPicker from './ConflictPicker.svelte'
import ProjectMain from './ProjectMain.svelte'
import { api } from './api'
import { arrowTo } from './arrows'
import { app, AppState, TAB_ORDER } from './state.svelte'
import type { Status } from './types'

describe('arrowTo', () => {
  it('steps, wraps round, and goes to the ends', () => {
    expect(arrowTo('ArrowRight', 0, 3)).toBe(1)
    expect(arrowTo('ArrowDown', 2, 3)).toBe(0)
    expect(arrowTo('ArrowLeft', 0, 3)).toBe(2)
    expect(arrowTo('Home', 2, 3)).toBe(0)
    expect(arrowTo('End', 0, 3)).toBe(2)
    expect(arrowTo('a', 0, 3)).toBeNull()
  })
})

describe('the project tabs', () => {
  afterEach(() => {
    app.status = null
  })

  it('are linked to their panel, and only the chosen one is in the Tab order', () => {
    app.status = { project: 'Song', branch: 'main', version: 'a', on_older_version: false, changes: [] } as unknown as Status
    render(ProjectMain)
    const tabs = screen.getAllByRole('tab')
    expect(tabs.map(t => t.textContent?.replace(/\d.*/, '').trim())).toEqual(['Changes', 'Tasks', 'Branches', 'History'])
    expect(tabs.map(t => t.tabIndex)).toEqual([0, -1, -1, -1]) // (it opens on the first: Changes)
    const panel = screen.getByRole('tabpanel')
    expect(panel.getAttribute('aria-labelledby')).toBe(tabs[0].id)
    expect(tabs[0].getAttribute('aria-controls')).toBe(panel.id)
  })

  it('move with the arrow keys', async () => {
    app.status = { project: 'Song', branch: 'main', version: 'a', on_older_version: false, changes: [] } as unknown as Status
    render(ProjectMain)
    const tabs = screen.getAllByRole('tab')
    tabs[0].focus()
    await fireEvent.keyDown(tabs[0], { key: 'ArrowRight' })
    expect(tabs[1].getAttribute('aria-selected')).toBe('true')
    expect(screen.getByRole('tabpanel').id).toBe('panel-tasks')
    expect(document.activeElement).toBe(tabs[1])
    await fireEvent.keyDown(tabs[1], { key: 'End' })
    expect(tabs[3].getAttribute('aria-selected')).toBe('true')
    expect(screen.getByRole('tabpanel').id).toBe('panel-history')
    await fireEvent.keyDown(tabs[3], { key: 'Home' })
    expect(screen.getByRole('tabpanel').id).toBe('panel-changes')
  })

  it('open on the first tab, even with tasks to do; the Tasks count stays', async () => {
    app.project = '/p'
    app.tasks = [{ id: 't-1', text: 'vocals', done: false }]
    app.status = { project: 'Song', branch: 'main', version: 'a', on_older_version: false, changes: [] } as unknown as Status
    const first = render(ProjectMain)
    expect(screen.getByRole('tabpanel').id).toBe('panel-changes')
    expect(screen.getByRole('tab', { name: /Tasks/ }).textContent).toMatch(/1 to do/)
    first.unmount()
    app.project = '/q'
    app.tabOrder = ['history', 'changes', 'tasks', 'branches']
    render(ProjectMain)
    expect(screen.getByRole('tabpanel').id).toBe('panel-history')
    app.tabOrder = [...TAB_ORDER]
    app.tasks = []
    app.project = ''
  })

  it('move with Alt+← and Alt+→, keep the order, and say where it went', async () => {
    const save = vi.spyOn(api, 'saveSettings').mockImplementation(async s => s as never)
    app.status = { project: 'Song', branch: 'main', version: 'a', on_older_version: false, changes: [] } as unknown as Status
    render(ProjectMain)
    const changes = screen.getByRole('tab', { name: /Changes/ })
    changes.focus()
    await fireEvent.keyDown(changes, { key: 'ArrowRight', altKey: true })
    await waitFor(() => expect(app.tabOrder).toEqual(['tasks', 'changes', 'branches', 'history']))
    expect(save).toHaveBeenLastCalledWith({ tab_order: ['tasks', 'changes', 'branches', 'history'] })
    expect(await screen.findByText('Changes moved to 2 of 4')).toBeTruthy()
    await waitFor(() => expect(document.activeElement?.id).toBe('tab-changes'))
    await fireEvent.keyDown(screen.getByRole('tab', { name: /Changes/ }), { key: 'ArrowLeft', altKey: true })
    await waitFor(() => expect(app.tabOrder[0]).toBe('changes'))
  })

  it('move by dragging one onto another', async () => {
    vi.spyOn(api, 'saveSettings').mockImplementation(async s => s as never)
    app.status = { project: 'Song', branch: 'main', version: 'a', on_older_version: false, changes: [] } as unknown as Status
    render(ProjectMain)
    const history = screen.getByRole('tab', { name: /History/ })
    const changes = screen.getByRole('tab', { name: /Changes/ })
    changes.getBoundingClientRect = () => ({ left: 0, width: 100, top: 0, height: 20, right: 100, bottom: 20, x: 0, y: 0, toJSON: () => ({}) })
    await fireEvent.dragStart(history)
    await fireEvent.dragOver(changes, { clientX: 10 }) // (its left half: before it)
    await fireEvent.drop(changes)
    await waitFor(() => expect(app.tabOrder).toEqual(['history', 'changes', 'tasks', 'branches']))
    app.tabOrder = [...TAB_ORDER]
  })

  it('read a broken or old saved order as the usual one, and Reset tab order puts it back', async () => {
    expect(AppState.tabsIn(['history', 'history', 'mixer'])).toEqual(['history', 'changes', 'tasks', 'branches'])
    expect(AppState.tabsIn('nope')).toEqual([...TAB_ORDER])
    const save = vi.spyOn(api, 'saveSettings').mockImplementation(async s => s as never)
    app.tabOrder = ['history', 'branches', 'tasks', 'changes']
    app.status = { project: 'Song', branch: 'main', version: 'a', on_older_version: false, changes: [] } as unknown as Status
    render(ProjectMain)
    await fireEvent.keyDown(screen.getByRole('button', { name: 'More' }), { key: 'ArrowDown' })
    await fireEvent.click(await screen.findByRole('menuitem', { name: /Reset tab order/ }))
    await waitFor(() => expect(app.tabOrder).toEqual([...TAB_ORDER]))
    expect(save).toHaveBeenLastCalledWith({ tab_order: [...TAB_ORDER] })
  })

  it('link Changes to Branches and Branches to History, moving focus into the tab they open', async () => {
    vi.spyOn(api, 'tags').mockResolvedValue({ tags: [], suggested: [] })
    vi.spyOn(api, 'diff').mockResolvedValue([] as never)
    const latest = { id: 'b'.repeat(40), parents: ['a'.repeat(40)], message: 'louder chorus take', time: new Date().toISOString(), author: 'sam' }
    app.project = '/p'
    app.status = { project: 'Song', branch: 'main', version: 'a'.repeat(40), on_older_version: false, changes: [] } as unknown as Status
    app.versions = [{ id: 'a'.repeat(40), parents: [], message: 'first', time: new Date().toISOString(), author: 'sam' }] as never
    app.allVersions = [latest, ...app.versions] as never
    app.branches = [{ key: 'main', name: 'main', head: 'a'.repeat(40), current: true },
      { key: 'idea', name: 'idea', head: latest.id, current: false, latest }] as never
    render(ProjectMain)
    expect(screen.getByText(/Saving on/).textContent).toMatch(/Saving on main/)
    await fireEvent.click(screen.getByRole('button', { name: /Switch….*opens Branches/ }))
    await new Promise(r => setTimeout(r, 0))
    expect(screen.getByRole('tab', { name: /Branches/ }).getAttribute('aria-selected')).toBe('true')
    expect(document.activeElement?.id).toBe('panel-branches')
    await fireEvent.click(screen.getByRole('button', { name: /See its versions on idea/ }))
    await new Promise(r => setTimeout(r, 0))
    expect(screen.getByRole('tabpanel').id).toBe('panel-history')
    expect(document.activeElement?.id).toBe('panel-history')
    expect(await screen.findByRole('heading', { name: 'louder chorus take' })).toBeTruthy()
    app.versions = []; app.allVersions = []; app.branches = []; app.project = ''
  })

  it('keep each tab as you left it: a filter, a search, and its scroll position', async () => {
    vi.spyOn(api, 'tags').mockResolvedValue({ tags: [], suggested: [] })
    vi.spyOn(api, 'history').mockResolvedValue({ versions: [], unsummarized: 0 } as never)
    app.project = '/p'
    app.tasks = [{ id: 't-1', text: 'vocals', done: false, stage: 'Recording' }, { id: 't-2', text: 'kick', done: false, stage: 'Mixing' }]
    app.status = { project: 'Song', branch: 'main', version: 'a', on_older_version: false, changes: [] } as unknown as Status
    const at = new Date().toISOString()
    app.versions = [{ id: 'b'.repeat(40), parents: ['a'.repeat(40)], message: 'chorus', time: at, author: 'sam' },
      { id: 'a'.repeat(40), parents: [], message: 'first', time: at, author: 'sam' }] as never
    const main = document.createElement('main')
    document.body.appendChild(main)
    render(ProjectMain, { target: main })
    const tab = (n: RegExp) => screen.getByRole('tab', { name: n })
    await fireEvent.click(tab(/Tasks/))
    await fireEvent.click(screen.getByRole('radio', { name: /Mixing/ }))
    main.scrollTop = 40 // (jsdom keeps what's set)
    await fireEvent.click(tab(/History/))
    await fireEvent.input(screen.getByRole('searchbox'), { target: { value: 'chorus' } })
    expect(main.scrollTop).toBe(0)
    await fireEvent.click(tab(/Tasks/))
    expect(main.scrollTop).toBe(40)
    expect(screen.getByRole('radio', { name: /Mixing/ }).getAttribute('aria-checked')).toBe('true') // (still filtered to Mixing)
    await fireEvent.click(tab(/History/))
    expect((screen.getByRole('searchbox') as HTMLInputElement).value).toBe('chorus')
    main.remove()
    app.tasks = []; app.versions = []; app.project = ''
  })

  it('keep Project check, Export, Notion, Refresh and Appearance in one menu', async () => {
    app.status = { project: 'Song', branch: 'main', version: 'a', on_older_version: false, changes: [] } as unknown as Status
    render(ProjectMain)
    const more = screen.getByRole('button', { name: 'More' })
    expect(more.getAttribute('aria-expanded')).toBe('false')
    await fireEvent.keyDown(more, { key: 'ArrowDown' })
    await new Promise(r => setTimeout(r, 0))
    const items = [...screen.getByRole('menu').querySelectorAll<HTMLElement>('[role^=menuitem]')]
    expect(items.map(i => i.textContent?.replace('●', '').trim())).toEqual(['Project check', 'Export…', 'Refresh', 'Milestones…', 'Stages…', 'Notion…', 'Dark', 'Light', 'Match my computer', 'Reset tab order', 'About and help…'])
    expect(document.activeElement).toBe(items[0])
    expect(screen.getByRole('menuitemradio', { name: 'Dark' }).getAttribute('aria-checked')).toBe('true')
    await fireEvent.keyDown(items[0], { key: 'Escape' })
    expect(screen.queryByRole('menu')).toBeNull()
    expect(document.activeElement).toBe(more)
  })

  it('say Notion is fine only while it is connected (a linked song alone isn’t)', async () => {
    app.status = { project: 'Song', branch: 'main', version: 'a', on_older_version: false, changes: [] } as unknown as Status
    const link = { song: 's', title: 'SONG', workspace: 'W', profile: 'Music Projects', comments: true, milestones: false,
      linked_at: '', synced_at: '' }
    const label = async () => {
      const { unmount } = render(ProjectMain)
      await fireEvent.click(screen.getByRole('button', { name: 'More' }))
      await new Promise(r => setTimeout(r, 0))
      const text = [...screen.getByRole('menu').querySelectorAll<HTMLElement>('[role^=menuitem]')]
        .map(i => i.textContent?.trim()).find(t => t?.startsWith('Notion'))
      unmount()
      return text
    }
    app.notion = { connection: { connected: false }, link } as never // (found in a live test: it said ✓)
    expect(await label()).toBe('Notion: needs a look')
    app.notion = { connection: { connected: true, workspace: 'W' }, link } as never
    expect(await label()).toBe('Notion ✓')
    app.notion = null
  })

  it('change the window’s appearance and keep it for the computer', async () => {
    const save = vi.spyOn(api, 'saveSettings').mockResolvedValue({ appearance: 'light', milestones: [], stages: [], check_updates: false })
    app.status = { project: 'Song', branch: 'main', version: 'a', on_older_version: false, changes: [] } as unknown as Status
    render(ProjectMain)
    await fireEvent.click(screen.getByRole('button', { name: 'More' }))
    await new Promise(r => setTimeout(r, 0))
    await fireEvent.click(screen.getByRole('menuitemradio', { name: 'Light' }))
    expect(document.documentElement.dataset.theme).toBe('light')
    expect(save).toHaveBeenCalledWith({ appearance: 'light' })
    app.appearance = 'dark'
    document.documentElement.dataset.theme = 'dark'
  })
})

describe('conflict choices', () => {
  it('move with the arrow keys', async () => {
    const conflicts = [{ key: 'k1', file: 'Song.als', unit: 'Bass', setting: 'Volume', ours: '-6 dB', theirs: '-3 dB' }]
    const choices: Record<string, string> = $state({}) // (nothing picked yet)
    render(ConflictPicker, { conflicts: conflicts as never, choices: choices as never, ours: 'main', theirs: 'idea' })
    const radios = screen.getAllByRole('radio')
    expect(radios.map(r => r.tabIndex)).toEqual([0, ...radios.slice(1).map(() => -1)])
    radios[0].focus()
    await fireEvent.keyDown(radios[0], { key: 'ArrowRight' })
    expect(radios[1].getAttribute('aria-checked')).toBe('true')
    expect(radios[1].tabIndex).toBe(0)
    expect(document.activeElement).toBe(radios[1])
    expect(choices.k1).toBe('theirs')
  })
})
