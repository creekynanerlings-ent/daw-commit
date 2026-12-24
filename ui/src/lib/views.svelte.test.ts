import { fireEvent, render, screen } from '@testing-library/svelte'
import { afterEach, describe, expect, it, vi } from 'vitest'
import ChangesView from './ChangesView.svelte'
import FileHistory from './FileHistory.svelte'
import Sidebar from './Sidebar.svelte'
import { ApiError, api } from './api'
import { app } from './state.svelte'
import type { FileVersion, Status } from './types'

const tick = () => new Promise(r => setTimeout(r, 0))

afterEach(() => {
  vi.restoreAllMocks()
  app.status = null
  app.projects = []
  app.project = ''
})

describe('Sidebar', () => {
  it('adds a project folder, tracking it, and opens it', async () => {
    const add = vi.spyOn(api, 'addProject').mockResolvedValue([{ path: '/m/Song Project', name: 'Song' }] as never)
    const open = vi.spyOn(app, 'open').mockResolvedValue(undefined)
    render(Sidebar)
    await fireEvent.click(screen.getByRole('button', { name: '+ Add project' }))
    await fireEvent.input(screen.getByRole('textbox', { name: 'Project folder' }), { target: { value: ' /m/Song Project ' } })
    expect((screen.getByRole('checkbox', { name: 'Start tracking it' }) as HTMLInputElement).checked).toBe(true)
    await fireEvent.click(screen.getByRole('button', { name: 'Add' }))
    await tick()
    expect(add).toHaveBeenCalledWith('/m/Song Project', true)
    expect(open).toHaveBeenCalledWith('/m/Song Project')
  })

  it('says why a folder can’t be added, so a screen reader hears it', async () => {
    vi.spyOn(api, 'addProject').mockRejectedValue(new ApiError(400, { code: 'usage', message: "/m/x isn't an Ableton Live project: it has no Live Set" }))
    render(Sidebar)
    await fireEvent.click(screen.getByRole('button', { name: '+ Add project' }))
    await fireEvent.input(screen.getByRole('textbox', { name: 'Project folder' }), { target: { value: '/m/x' } })
    await fireEvent.click(screen.getByRole('button', { name: 'Add' }))
    await tick()
    expect(screen.getByRole('alert').textContent).toMatch(/isn't an Ableton Live project/)
  })
})

describe('ChangesView', () => {
  it('brings parked changes back', async () => {
    app.project = '/p'
    app.status = {
      project: 'Song', branch: 'main', version: 'aaaaaaaaaa', on_older_version: false, changes: [],
      parked: [{ branch: 'idea', files: 2 }],
    } as unknown as Status
    const act = vi.spyOn(app, 'act').mockResolvedValue(undefined)
    render(ChangesView)
    expect(screen.getByText('No changes')).toBeTruthy()
    expect((screen.getByRole('button', { name: 'Save version' }) as HTMLButtonElement).disabled).toBe(true)
    await fireEvent.click(screen.getByRole('button', { name: 'Bring here' }))
    expect(act).toHaveBeenCalledWith('Bringing changes back', expect.any(Function), expect.any(Function),
      { action: 'parked', body: { op: 'bring', place: 'idea' } })
  })
})

describe('FileHistory', () => {
  const v = (id: string, message: string) => ({ id, time: new Date().toISOString(), author: 'me', message, parents: [] })

  it('lists the versions that touched a file, and picks one', async () => {
    const h: FileVersion[] = [
      { version: v('bbbbbbbbbb', 'louder'), status: 'modified', path: 'Song.als' },
      { version: v('aaaaaaaaaa', 'first'), status: 'renamed', path: 'Song.als', from: 'Old.als' },
    ]
    vi.spyOn(api, 'fileHistory').mockResolvedValue(h)
    const onpick = vi.fn()
    render(FileHistory, { path: 'Song.als', onpick })
    await tick()
    expect(screen.getByRole('region', { name: 'History of Song.als' })).toBeTruthy()
    expect(screen.getByText(/moved from Old.als/)).toBeTruthy()
    await fireEvent.click(screen.getByText('louder'))
    expect(onpick).toHaveBeenCalledWith('bbbbbbbbbb')
  })

  it('says when it can’t read the history', async () => {
    vi.spyOn(api, 'fileHistory').mockRejectedValue(new Error('The engine stopped'))
    render(FileHistory, { path: 'Song.als' })
    await tick()
    expect(screen.getByText('The engine stopped')).toBeTruthy()
  })
})
