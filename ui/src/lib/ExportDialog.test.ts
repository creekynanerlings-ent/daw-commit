import { fireEvent, render, screen } from '@testing-library/svelte'
import { afterEach, describe, expect, it, vi } from 'vitest'
import ExportDialog from './ExportDialog.svelte'
import { api } from './api'
import { app } from './state.svelte'

const tick = () => new Promise(r => setTimeout(r, 0))

afterEach(() => {
  vi.restoreAllMocks()
  app.project = ''
})

describe('ExportDialog', () => {
  it('saves a file to Downloads and says which', async () => {
    app.project = '/p'
    const save = vi.spyOn(api, 'saveData').mockResolvedValue({ written: '/Users/s/Downloads/Song - tasks.csv', format: 'csv' })
    render(ExportDialog, { onclose: () => {} })
    await fireEvent.click(screen.getByRole('button', { name: /^Tasks/ }))
    await tick()
    expect(save).toHaveBeenCalledWith('/p', 'csv', 'tasks')
    expect(screen.getByRole('status').textContent).toContain('Song - tasks.csv')
  })

  it('keeps actions under Advanced, and adds, tries and removes one', async () => {
    app.project = '/p'
    const one = { id: 'a-1', project: '/p', on: ['version.saved'], webhook: 'https://hooks.example/x', name: 'Zap' }
    const actions = vi.spyOn(api, 'actions').mockResolvedValue({ actions: [], events: [], log: [] })
    const add = vi.spyOn(api, 'addAction').mockResolvedValue({ action: one })
    render(ExportDialog, { onclose: () => {} })
    expect(screen.queryByRole('textbox', { name: 'Web address' })).toBeNull()
    expect(actions).not.toHaveBeenCalled() // (nothing read until Advanced is opened)
    await fireEvent.click(screen.getByRole('button', { name: /Advanced/ }))
    await tick()
    await fireEvent.input(screen.getByRole('textbox', { name: 'Web address' }), { target: { value: ' https://hooks.example/x ' } })
    actions.mockResolvedValue({ actions: [one], events: [], log: [] })
    await fireEvent.click(screen.getByRole('button', { name: 'Add' }))
    await tick()
    expect(add).toHaveBeenCalledWith('/p', { on: ['version.saved'], webhook: 'https://hooks.example/x', name: '', all_projects: false })
    expect(screen.getByText('Zap')).toBeTruthy()
    const test = vi.spyOn(api, 'testAction').mockResolvedValue({ tested: 'a-1', ok: true, said: 'sent (200)' })
    await fireEvent.click(screen.getByRole('button', { name: 'Try it' }))
    await tick()
    expect(test).toHaveBeenCalledWith('/p', 'a-1')
    expect(screen.getByText('Worked: sent (200)')).toBeTruthy()
    const remove = vi.spyOn(api, 'removeAction').mockResolvedValue({} as never)
    await fireEvent.click(screen.getByRole('button', { name: 'Remove Zap' }))
    expect(remove).toHaveBeenCalledWith('/p', 'a-1')
  })
})
