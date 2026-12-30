import { fireEvent, render, screen } from '@testing-library/svelte'
import { afterEach, describe, expect, it, vi } from 'vitest'
import ConflictPicker from './ConflictPicker.svelte'
import ProjectMain from './ProjectMain.svelte'
import { api } from './api'
import { arrowTo } from './arrows'
import { app } from './state.svelte'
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
    expect(tabs.map(t => t.textContent?.replace(/\d.*/, '').trim())).toEqual(['Tasks', 'Changes', 'History', 'Branches'])
    expect(tabs.map(t => t.tabIndex)).toEqual([-1, 0, -1, -1]) // (it opens on Changes: nothing to do yet)
    const panel = screen.getByRole('tabpanel')
    expect(panel.getAttribute('aria-labelledby')).toBe(tabs[1].id)
    expect(tabs[1].getAttribute('aria-controls')).toBe(panel.id)
  })

  it('move with the arrow keys', async () => {
    app.status = { project: 'Song', branch: 'main', version: 'a', on_older_version: false, changes: [] } as unknown as Status
    render(ProjectMain)
    const tabs = screen.getAllByRole('tab')
    tabs[1].focus()
    await fireEvent.keyDown(tabs[1], { key: 'ArrowRight' })
    expect(tabs[2].getAttribute('aria-selected')).toBe('true')
    expect(document.activeElement).toBe(tabs[2])
    await fireEvent.keyDown(tabs[2], { key: 'End' })
    expect(tabs[3].getAttribute('aria-selected')).toBe('true')
    expect(screen.getByRole('tabpanel').id).toBe('panel-branches')
    await fireEvent.keyDown(tabs[3], { key: 'Home' })
    expect(screen.getByRole('tabpanel').id).toBe('panel-tasks')
  })

  it('open on Tasks when there’s something to do and nothing changed, else on Changes', async () => {
    app.project = '/p'
    app.tasks = [{ id: 't-1', text: 'vocals', done: false }]
    app.status = { project: 'Song', branch: 'main', version: 'a', on_older_version: false, changes: [] } as unknown as Status
    const first = render(ProjectMain)
    expect(screen.getByRole('tabpanel').id).toBe('panel-tasks')
    expect(screen.getByRole('tab', { name: /Tasks/ }).textContent).toMatch(/1 to do/)
    first.unmount()
    app.project = '/q'
    app.status = { project: 'Song', branch: 'main', version: 'a', on_older_version: false,
      changes: [{ path: 'Song.als', status: 'modified' }] } as unknown as Status
    render(ProjectMain)
    expect(screen.getByRole('tabpanel').id).toBe('panel-changes')
    app.tasks = []
    app.project = ''
  })

  it('keep Project check, Export, Notion, Refresh and Appearance in one menu', async () => {
    app.status = { project: 'Song', branch: 'main', version: 'a', on_older_version: false, changes: [] } as unknown as Status
    render(ProjectMain)
    const more = screen.getByRole('button', { name: 'More' })
    expect(more.getAttribute('aria-expanded')).toBe('false')
    await fireEvent.keyDown(more, { key: 'ArrowDown' })
    await new Promise(r => setTimeout(r, 0))
    const items = [...screen.getByRole('menu').querySelectorAll<HTMLElement>('[role^=menuitem]')]
    expect(items.map(i => i.textContent?.replace('●', '').trim())).toEqual(['Project check', 'Export…', 'Notion…', 'Milestones…', 'Stages…', 'Refresh', 'Dark', 'Light', 'Match my computer'])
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
    const save = vi.spyOn(api, 'saveSettings').mockResolvedValue({ appearance: 'light', milestones: [], stages: [] })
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
