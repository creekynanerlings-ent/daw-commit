import { fireEvent, render, screen } from '@testing-library/svelte'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import Toasts from './Toasts.svelte'
import { api } from './api'
import { app } from './state.svelte'

beforeEach(() => vi.useFakeTimers())
afterEach(() => {
  vi.useRealTimers()
  app.toasts = []
  app.toastsHeld = false
})

describe('toasts', () => {
  it('reads errors out at once, and keeps them until dismissed', async () => {
    render(Toasts)
    app.toast('error', 'The backup didn’t work', 'Free some disk space, then try again')
    await vi.advanceTimersByTimeAsync(0)
    const alert = screen.getByRole('alert')
    expect(alert.textContent).toContain('The backup didn’t work')
    expect(alert.textContent).toContain('Error:')
    await vi.advanceTimersByTimeAsync(60_000)
    expect(screen.getByText('The backup didn’t work')).toBeTruthy()
    await fireEvent.click(screen.getByRole('button', { name: 'Dismiss' }))
    expect(screen.queryByText('The backup didn’t work')).toBeNull()
  })

  it('reads the others out politely, and takes them away after a while', async () => {
    render(Toasts)
    app.toast('ok', 'Saved version 1234')
    await vi.advanceTimersByTimeAsync(0)
    expect(screen.getByRole('status').textContent).toContain('Saved version 1234')
    await vi.advanceTimersByTimeAsync(5000)
    expect(screen.queryByText('Saved version 1234')).toBeNull()
  })

  it('keeps them while the pointer is on them', async () => {
    const { container } = render(Toasts)
    app.toast('info', 'Parked your changes')
    await vi.advanceTimersByTimeAsync(0)
    await fireEvent.mouseEnter(container.querySelector('.toasts') as Element)
    await vi.advanceTimersByTimeAsync(20_000)
    expect(screen.getByText('Parked your changes')).toBeTruthy()
    await fireEvent.mouseLeave(container.querySelector('.toasts') as Element)
    await vi.advanceTimersByTimeAsync(2000)
    expect(screen.queryByText('Parked your changes')).toBeNull()
  })

  it('offers Undo after a discard, for longer, and Undo puts it back', async () => {
    render(Toasts)
    app.project = '/p'
    const act = vi.spyOn(app, 'act').mockResolvedValue(undefined)
    const undo = vi.spyOn(api, 'undoDiscard').mockResolvedValue({ undone: true, paths: ['Song.als'] })
    app.discarded('Discarded your changes to Song.als')
    await vi.advanceTimersByTimeAsync(5000)
    expect(screen.getByText('Discarded your changes to Song.als')).toBeTruthy() // (still there)
    await fireEvent.click(screen.getByRole('button', { name: 'Undo' }))
    expect(screen.queryByText('Discarded your changes to Song.als')).toBeNull()
    expect(act).toHaveBeenCalledWith('Putting it back', expect.any(Function), expect.any(Function),
      { action: 'discard', body: { undo: true } })
    await act.mock.calls[0][1]()
    expect(undo).toHaveBeenCalledWith('/p')
    vi.restoreAllMocks()
  })

  it('offers Undo after discarding parked changes: they come back', async () => {
    render(Toasts)
    app.project = '/p'
    const act = vi.spyOn(app, 'act').mockResolvedValue(undefined)
    const restore = vi.spyOn(api, 'restoreParked').mockResolvedValue({})
    app.discardedParked('idea')
    await vi.advanceTimersByTimeAsync(0)
    await fireEvent.click(screen.getByRole('button', { name: 'Undo' }))
    await act.mock.calls[0][1]()
    expect(restore).toHaveBeenCalledWith('/p', 'idea')
    await vi.advanceTimersByTimeAsync(13_000)
    vi.restoreAllMocks()
  })

  it('offers Undo after a discard Live had to close the set for', async () => {
    app.project = '/p'
    vi.spyOn(api, 'liveActionState').mockResolvedValue({
      action: 'discard', state: 'done', set: 'Song.als', message: '', ok: true,
      result: { ok: true, result: { discarded: [], can_undo: true } },
    })
    vi.spyOn(app, 'refresh').mockResolvedValue(undefined)
    const said = vi.spyOn(app, 'discarded')
    await app.followHandOff()
    expect(said).toHaveBeenCalledWith('Discarded')
    vi.restoreAllMocks()
  })
})
