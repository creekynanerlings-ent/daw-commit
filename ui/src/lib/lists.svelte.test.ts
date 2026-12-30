import { fireEvent, render, screen, waitFor, within } from '@testing-library/svelte'
import axe from 'axe-core'
import { afterEach, describe, expect, it, vi } from 'vitest'
import ColorPicker from './ColorPicker.svelte'
import ListsDialog from './ListsDialog.svelte'
import TaskList from './TaskList.svelte'
import VersionLabels from './VersionLabels.svelte'
import { api } from './api'
import { colorName, contrast, ink } from './colors'
import { app } from './state.svelte'
import type { ListItem, Version } from './types'

const last = () => app.toasts[app.toasts.length - 1]
const items = (...names: string[]): ListItem[] => names.map(name => ({ name, color: '#93b2ff' }))
const ver = (extra: Partial<Version> = {}): Version =>
  ({ id: 'a'.padEnd(64, '0'), time: '2026-12-20T10:00:00Z', author: 'Sam', message: 'Take a', parents: [], ...extra })

afterEach(() => {
  vi.restoreAllMocks()
  app.project = ''
  app.tasks = []
  app.toasts = []
  app.milestones = items('Demo', 'Mix', 'Master')
  app.stages = items('Recording', 'Mixing')
})

describe('colours', () => {
  it('stay readable in the dark and the light window', () => {
    for (const c of ['#ffff00', '#111111', '#93b2ff', '#7a4a1c', '#ffffff', '#a678ff']) {
      const dark = ink(c, true)
      const light = ink(c, false)
      // (the text on its own 14% tint, on each window's panel)
      expect(contrast(dark, '#161021')).toBeGreaterThan(4.5)
      expect(contrast(light, '#ffffff')).toBeGreaterThan(4.5)
    }
    expect(ink('#93b2ff', true)).toBe('#93b2ff') // (already readable: kept as it is)
  })

  it('have names, for screen readers', () => {
    expect(colorName('#ff9a76')).toBe('light orange')
    expect(colorName('#3550c8')).toBe('blue')
    expect(colorName('#808080')).toBe('grey')
  })
})

describe('ColorPicker', () => {
  it('turns the wheel from the keyboard, takes a code, and keeps it only with Done', async () => {
    const onpick = vi.fn()
    const onclose = vi.fn()
    render(ColorPicker, { value: '#ff0000', label: 'Colour of “Mix”', onpick, onclose })
    const wheel = screen.getByRole('slider', { name: /Colour wheel/ })
    expect(wheel.getAttribute('aria-valuenow')).toBe('0')
    await fireEvent.keyDown(wheel, { key: 'ArrowRight', shiftKey: true })
    expect(wheel.getAttribute('aria-valuenow')).toBe('15')
    await fireEvent.keyDown(wheel, { key: 'ArrowDown' })
    expect(wheel.getAttribute('aria-valuetext')).toMatch(/strength 95%/)
    const code = screen.getByLabelText('Colour code') as HTMLInputElement
    await fireEvent.input(code, { target: { value: '#3fbf6f' } })
    await fireEvent.change(code)
    expect(wheel.getAttribute('aria-valuetext')).toMatch(/^green/)
    await fireEvent.click(screen.getByRole('button', { name: 'light blue' }))
    await fireEvent.click(screen.getByRole('button', { name: 'Done' }))
    expect(onpick).toHaveBeenCalledWith('#93b2ff')
    await fireEvent.keyDown(wheel, { key: 'Escape' })
    expect(onclose).toHaveBeenCalled()
  })
})

describe('ListsDialog', () => {
  it('adds, renames with Undo, moves by keyboard, recolours and removes', async () => {
    const change = vi.spyOn(api, 'changeList').mockImplementation(async (kind, c) => {
      if (c.op === 'rename') return { stages: items('Recording', 'Mix down'), songs: [{ name: 'Song', path: '/p', count: 2 }], skipped: [] }
      if (c.op === 'remove') return { stages: items('Recording'), removed: { name: 'Mixing', color: '#93b2ff' } }
      return { stages: app.stages }
    })
    vi.spyOn(app, 'refresh').mockResolvedValue()
    render(ListsDialog, { kind: 'stages', onclose: () => {} })
    await fireEvent.input(screen.getByLabelText('New stage'), { target: { value: 'Sound design' } })
    await fireEvent.click(screen.getByRole('button', { name: 'Add' }))
    expect(change).toHaveBeenLastCalledWith('stages', expect.objectContaining({ op: 'add', name: 'Sound design' }))

    await fireEvent.keyDown(screen.getByRole('button', { name: /^Mixing: rename/ }), { key: 'ArrowUp', altKey: true })
    expect(change).toHaveBeenLastCalledWith('stages', { op: 'move', name: 'Mixing', pos: 1 })

    await fireEvent.click(screen.getByRole('button', { name: /^Mixing: rename/ }))
    const box = screen.getByLabelText('New name for “Mixing”')
    await fireEvent.input(box, { target: { value: 'Mix down' } })
    await fireEvent.click(screen.getByRole('button', { name: 'Rename' }))
    expect(change).toHaveBeenLastCalledWith('stages', { op: 'rename', name: 'Mixing', to: 'Mix down' })
    await waitFor(() => expect(last()?.text).toBe('Renamed “Mixing” to “Mix down” (2 tasks in 1 song)'))
    last()!.action!.run()
    expect(change).toHaveBeenLastCalledWith('stages', { op: 'rename', name: 'Mix down', to: 'Mixing' })
    await new Promise(r => setTimeout(r, 0)) // (the Undo's answer)

    app.stages = items('Recording', 'Mixing')
    await new Promise(r => setTimeout(r, 0))
    const dot = await screen.findByRole('button', { name: 'Colour of “Mixing”: light blue' })
    await fireEvent.click(dot)
    expect(dot.getAttribute('aria-expanded')).toBe('true')
    const picker = screen.getByRole('group', { name: 'Colour of “Mixing”' })
    // (the picker has the dialog to itself: in a short plug-in window it fell below the edge)
    expect(screen.queryByRole('button', { name: /^Recording: rename it/ })).toBeNull()
    expect(screen.queryByLabelText('New stage')).toBeNull()
    expect(screen.queryByRole('button', { name: 'Done' })).toBe(within(picker).getByRole('button', { name: 'Done' }))
    await fireEvent.click(within(picker).getByRole('button', { name: 'green' }))
    await fireEvent.click(within(picker).getByRole('button', { name: 'Done' }))
    expect(change).toHaveBeenLastCalledWith('stages', { op: 'color', name: 'Mixing', color: '#5fd08a' })
    expect(await screen.findByRole('button', { name: /^Recording: rename it/ })).toBeTruthy() // (the list is back)

    await fireEvent.click(screen.getByRole('button', { name: 'Remove the stage “Mixing”' }))
    await waitFor(() => expect(last()?.text).toBe('Removed the stage “Mixing”'))
    last()!.action!.run()
    expect(change).toHaveBeenLastCalledWith('stages', { op: 'add', name: 'Mixing', color: '#93b2ff', pos: 2 })
  })

  it('asks before going back to the usual ones, and passes axe', async () => {
    const change = vi.spyOn(api, 'changeList').mockResolvedValue({ milestones: app.milestones })
    const { container } = render(ListsDialog, { kind: 'milestones', onclose: () => {} })
    await fireEvent.click(screen.getByRole('button', { name: 'Reset to the usual six' }))
    expect(change).not.toHaveBeenCalled()
    await fireEvent.click(screen.getByRole('button', { name: 'Reset' }))
    expect(change).toHaveBeenCalledWith('milestones', { op: 'reset' })
    const r = await axe.run(container, { rules: { 'color-contrast': { enabled: false }, region: { enabled: false } } })
    expect(r.violations.map(v => v.id)).toEqual([])
  })
})

describe('Tasks with your own stages', () => {
  it('offers your stages, and shows one not in the list in grey', async () => {
    app.stages = items('Recording', 'Sound design')
    render(TaskList, { tasks: [{ id: 't1', text: 'pads', done: false, stage: 'Old stage' }] })
    const pick = screen.getByLabelText('Stage of “pads”') as HTMLSelectElement
    expect([...pick.options].map(o => o.value)).toEqual(['', 'Recording', 'Sound design', 'Old stage'])
    expect(pick.style.getPropertyValue('--c')).toBe('var(--muted)')
  })
})

describe('A tag on one version', () => {
  it('can be renamed there, and an own tag can join your milestones', async () => {
    app.project = '/p'
    vi.spyOn(app, 'act').mockImplementation(async (_w, fn) => fn() as never)
    const rename = vi.spyOn(api, 'renameTag').mockResolvedValue({ version: 'a' } as never)
    vi.spyOn(api, 'tag').mockResolvedValue({ version: 'a' } as never)
    const change = vi.spyOn(api, 'changeList').mockResolvedValue({ milestones: app.milestones })
    const v = ver({ tags: ['Mix'] })
    render(VersionLabels, { version: v })
    await fireEvent.click(screen.getByRole('button', { name: 'Mix: rename it on this version' }))
    await fireEvent.input(screen.getByLabelText('New name for the tag Mix on this version'), { target: { value: 'Rough mix' } })
    await fireEvent.click(screen.getByRole('button', { name: 'Rename' }))
    expect(rename).toHaveBeenCalledWith('/p', v.id, 'Mix', 'Rough mix')

    await fireEvent.click(screen.getByRole('button', { name: '+ Tag' }))
    await fireEvent.input(screen.getByLabelText('Your own tag'), { target: { value: 'Vocals done' } })
    const keep = screen.getByLabelText('Add to my milestones') as HTMLInputElement
    expect(keep.checked).toBe(false) // (every song shares the list: only when asked)
    await fireEvent.click(keep)
    await fireEvent.click(screen.getByRole('button', { name: 'Tag' }))
    await waitFor(() => expect(change).toHaveBeenCalledWith('milestones', { op: 'add', name: 'Vocals done' }))
  })

  it('leaves an own tag out of your milestones unless you tick it', async () => {
    app.project = '/p'
    vi.spyOn(app, 'act').mockImplementation(async (_w, fn) => fn() as never)
    const tag = vi.spyOn(api, 'tag').mockResolvedValue({ version: 'a' } as never)
    const change = vi.spyOn(api, 'changeList').mockResolvedValue({ milestones: app.milestones })
    render(VersionLabels, { version: ver({ tags: [] }) })
    await fireEvent.click(screen.getByRole('button', { name: '+ Tag' }))
    await fireEvent.input(screen.getByLabelText('Your own tag'), { target: { value: 'mix v3' } })
    await fireEvent.click(screen.getByRole('button', { name: 'Tag' }))
    await waitFor(() => expect(tag).toHaveBeenCalled())
    expect(change).not.toHaveBeenCalled()
  })
})

describe('A stage Notion left out', () => {
  const link = (left?: Record<string, string>) => ({
    connection: { connected: true, workspace: 'W' },
    link: { song: 's', title: 'SONG', workspace: 'W', profile: 'Music Projects', comments: true, milestones: false,
      ...(left ? { stages_left_out: left } : {}) },
  }) as never

  it('is said once, even after a quiet sync, and its tasks say "Not in Notion"', async () => {
    app.project = '/p'
    const why = "Notion's options can't have a comma"
    vi.spyOn(api, 'notion').mockResolvedValue(link({ 'Vocals, comp': why }))
    vi.spyOn(api, 'notionSync').mockResolvedValue({ sent: 1, pulled: 1, added: 0, left: 0 })
    vi.spyOn(api, 'tasks').mockResolvedValue([])
    await app.syncNotion(true)
    expect(last()?.text).toBe(`Notion left the stage “Vocals, comp” out of Task Type: ${why}. Those tasks have no Task Type there.`)
    const n = app.toasts.length
    await app.syncNotion(true)
    expect(app.toasts.length).toBe(n) // (once)

    app.stages = items('Vocals, comp', 'Mixing')
    render(TaskList, { tasks: [{ id: 't1', text: 'comp it', done: false, stage: 'Vocals, comp' },
      { id: 't2', text: 'tame it', done: false, stage: 'Mixing' }] })
    expect(screen.getAllByText('Not in Notion')).toHaveLength(1)
    expect(screen.getByLabelText(`“Vocals, comp” isn't in Notion: ${why}`)).toBeTruthy()
    app.notion = null
  })
})
