import { fireEvent, render, screen, waitFor } from '@testing-library/svelte'
import axe from 'axe-core'
import { afterEach, describe, expect, it, vi } from 'vitest'
import AboutDialog from './AboutDialog.svelte'
import ProjectMain from './ProjectMain.svelte'
import { api } from './api'
import { app } from './state.svelte'
import type { Status } from './types'

afterEach(() => {
  vi.restoreAllMocks()
  app.checkUpdates = false
  app.update = null
  app.updateDismissed = false
  app.status = null
})

describe('About and help', () => {
  it('makes a problem report to copy, and sends nothing itself', async () => {
    vi.spyOn(api, 'version').mockResolvedValue({ version: '0.2.0', platform: 'darwin' })
    const report = vi.spyOn(api, 'report').mockResolvedValue({ text: 'DAW Commit problem report\nDAW Commit: 0.2.0\n' })
    const write = vi.fn().mockResolvedValue(undefined)
    Object.defineProperty(navigator, 'clipboard', { value: { writeText: write }, configurable: true })
    render(AboutDialog, { onclose: () => {} })
    expect(await screen.findByRole('heading', { name: 'DAW Commit 0.2.0' })).toBeTruthy()
    expect(report).not.toHaveBeenCalled() // (only when asked)
    await fireEvent.click(screen.getByRole('button', { name: 'Make a problem report' }))
    const box = await screen.findByRole('textbox', { name: 'Problem report' }) as HTMLTextAreaElement
    expect(box.value).toMatch(/^DAW Commit problem report/)
    await fireEvent.click(screen.getByRole('button', { name: 'Copy' }))
    await waitFor(() => expect(screen.getByRole('status').textContent).toBe('Copied'))
    expect(write).toHaveBeenCalledWith(box.value)
    const results = await axe.run(document.body, { rules: { region: { enabled: false }, 'color-contrast': { enabled: false } } })
    expect(results.violations.map(v => v.id)).toEqual([])
  })

  it('turns the update check on only when ticked, and opens only its own pages', async () => {
    vi.spyOn(api, 'version').mockResolvedValue({ version: '0.2.0', platform: 'darwin' })
    const save = vi.spyOn(api, 'saveSettings').mockResolvedValue({ appearance: 'dark', milestones: [], stages: [], check_updates: true })
    const update = vi.spyOn(api, 'update').mockResolvedValue({ enabled: true, current: '0.2.0', latest: '0.3.0', url: 'u', newer: true })
    const open = vi.spyOn(api, 'openLink').mockResolvedValue({} as never)
    render(AboutDialog, { onclose: () => {} })
    const box = screen.getByRole('checkbox', { name: /Tell me when a new version is out/ }) as HTMLInputElement
    expect(box.checked).toBe(false)
    expect(update).not.toHaveBeenCalled()
    await fireEvent.click(box)
    expect(save).toHaveBeenCalledWith({ check_updates: true })
    await waitFor(() => expect(screen.getByText(/0\.3\.0 is out/)).toBeTruthy())
    await fireEvent.click(screen.getByRole('button', { name: 'See what’s new' }))
    await fireEvent.click(screen.getByRole('button', { name: 'User guide' }))
    expect(open.mock.calls.map(c => c[0])).toEqual(['release', 'guide'])
  })
})

describe('the update note', () => {
  it('shows above the tabs when a newer version is out, and can be hidden', async () => {
    app.status = { project: 'Song', branch: 'main', version: 'a', on_older_version: false, changes: [] } as unknown as Status
    app.update = { enabled: true, current: '0.2.0', latest: '0.3.0', url: 'u', newer: true }
    render(ProjectMain)
    expect(screen.getByText('DAW Commit 0.3.0 is out.')).toBeTruthy()
    await fireEvent.click(screen.getByRole('button', { name: 'Hide this note' }))
    expect(screen.queryByText('DAW Commit 0.3.0 is out.')).toBeNull()
  })

  it('never shows while the check is off', () => {
    app.status = { project: 'Song', branch: 'main', version: 'a', on_older_version: false, changes: [] } as unknown as Status
    render(ProjectMain)
    expect(screen.queryByText(/is out\./)).toBeNull()
  })
})
