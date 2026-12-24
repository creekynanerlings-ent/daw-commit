import { fireEvent, render, screen } from '@testing-library/svelte'
import { afterEach, describe, expect, it, vi } from 'vitest'
import BranchesView from './BranchesView.svelte'
import ChangesView from './ChangesView.svelte'
import ConfirmDialog from './ConfirmDialog.svelte'
import Sidebar from './Sidebar.svelte'
import { app } from './state.svelte'
import type { Status } from './types'

const tick = () => new Promise(r => setTimeout(r, 0))

afterEach(() => {
  app.confirming?.answer(false)
  app.status = null
  app.branches = []
  app.projects = []
  vi.restoreAllMocks()
})

describe('app.confirm', () => {
  it('asks in its own dialog, with Cancel focused', async () => {
    render(ConfirmDialog)
    const answer = app.confirm({ title: 'Discard it?', text: 'Gone for good.', yes: 'Discard', danger: true })
    await tick()
    expect(screen.getByRole('dialog', { name: 'Discard it?' })).toBeTruthy()
    expect(screen.getByText('Gone for good.')).toBeTruthy()
    expect(document.activeElement?.textContent).toBe('Cancel')
    await fireEvent.click(screen.getByRole('button', { name: 'Discard' }))
    expect(await answer).toBe(true)
    await tick()
    expect(screen.queryByRole('dialog')).toBeNull()
  })

  it('answers no to Cancel and to Esc', async () => {
    render(ConfirmDialog)
    let answer = app.confirm({ title: 'Sure?', text: '', yes: 'Yes' })
    await tick()
    await fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
    expect(await answer).toBe(false)
    answer = app.confirm({ title: 'Sure?', text: '', yes: 'Yes' })
    await tick()
    await fireEvent.keyDown(screen.getByRole('dialog'), { key: 'Escape' })
    expect(await answer).toBe(false)
  })
})

describe('asking before throwing things away', () => {
  function changed() {
    app.project = '/p'
    app.status = {
      project: 'Song', branch: 'main', version: 'aaaaaaaaaa', on_older_version: false,
      changes: [{ path: 'Song.als', status: 'modified' }],
      parked: [{ branch: 'idea', files: 2 }],
    } as unknown as Status
  }

  it('discards a change only after a yes', async () => {
    changed()
    const act = vi.spyOn(app, 'act').mockResolvedValue(undefined)
    render(ChangesView)
    render(ConfirmDialog)
    await fireEvent.click(screen.getAllByRole('button', { name: 'Discard' })[0])
    await tick()
    expect(screen.getByRole('dialog', { name: 'Discard your changes to Song.als?' })).toBeTruthy()
    await fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
    await tick()
    expect(act).not.toHaveBeenCalled()

    await fireEvent.click(screen.getAllByRole('button', { name: 'Discard' })[0])
    await tick()
    const dlg = screen.getByRole('dialog')
    await fireEvent.click(dlg.querySelector('button.danger') as HTMLElement)
    await tick()
    expect(act).toHaveBeenCalledWith('Discarding', expect.any(Function), expect.any(Function), expect.anything())
  })

  it('discards parked changes only after a yes', async () => {
    changed()
    const act = vi.spyOn(app, 'act').mockResolvedValue(undefined)
    render(ChangesView)
    render(ConfirmDialog)
    const buttons = screen.getAllByRole('button', { name: 'Discard' })
    await fireEvent.click(buttons[buttons.length - 1])
    await tick()
    expect(screen.getByRole('dialog', { name: 'Discard these parked changes?' })).toBeTruthy()
    await fireEvent.click(screen.getByRole('dialog').querySelector('button.danger') as HTMLElement)
    await tick()
    expect(act).toHaveBeenCalledWith('Discarding parked changes', expect.any(Function), expect.any(Function), expect.anything())
  })

  it('puts a branch away only after a yes', async () => {
    app.project = '/p'
    app.status = { project: 'Song', branch: 'main', version: 'b', on_older_version: false, changes: [] } as unknown as Status
    app.branches = [
      { key: 'main', name: 'main', head: 'bbbbbbbbbb', current: true },
      { key: 'idea', name: 'idea', head: 'cccccccccc', current: false },
    ]
    const act = vi.spyOn(app, 'act').mockResolvedValue(undefined)
    render(BranchesView)
    render(ConfirmDialog)
    await fireEvent.click(screen.getByRole('button', { name: 'Put idea away' }))
    await tick()
    expect(screen.getByRole('dialog', { name: 'Put idea away?' })).toBeTruthy()
    expect(screen.queryByText(/dcm /)).toBeNull()
    await fireEvent.click(screen.getByRole('button', { name: 'Put it away' }))
    await tick()
    expect(act).toHaveBeenCalledWith('Archiving', expect.any(Function), expect.any(Function))
  })

  it('takes a project off the list only after a yes', async () => {
    app.projects = [{ path: '/a', name: 'Song A' }] as never
    render(Sidebar)
    render(ConfirmDialog)
    await fireEvent.click(screen.getByRole('button', { name: 'Take Song A off the list' }))
    await tick()
    expect(screen.getByRole('dialog', { name: 'Take Song A off the list?' })).toBeTruthy()
    await fireEvent.click(screen.getByRole('button', { name: 'Cancel' }))
    await tick()
    expect(app.projects).toHaveLength(1)
  })
})
