import { render, screen } from '@testing-library/svelte'
import { afterEach, describe, expect, it, vi } from 'vitest'
import ProjectMain from './ProjectMain.svelte'
import { api } from './api'
import { app } from './state.svelte'
import type { Progress } from './types'

afterEach(() => {
  vi.useRealTimers()
  vi.restoreAllMocks()
  app.working = ''
  app.progress = null
})

describe('reading a big song', () => {
  it('asks how far reading the files has got while an action runs, and stops after', async () => {
    vi.useFakeTimers()
    app.project = '/Music/Big Song Project'
    vi.spyOn(app, 'refresh').mockResolvedValue()
    vi.spyOn(app, 'loadProjects').mockResolvedValue()
    let p: Progress | null = { done: 1_200_000_000, total: 2_400_000_000, files_done: 90, files: 201, seconds: 4 }
    const asked = vi.spyOn(api, 'progress').mockImplementation(async () => p)
    let finish!: () => void
    const saving = app.act('Saving a version', () => new Promise<void>(r => (finish = r)))
    await vi.advanceTimersByTimeAsync(1100)
    expect(asked).toHaveBeenCalledWith('/Music/Big Song Project')
    expect(app.progress?.done).toBe(1_200_000_000)
    p = null
    finish()
    await saving
    const calls = asked.mock.calls.length
    await vi.advanceTimersByTimeAsync(3000)
    expect(asked.mock.calls.length).toBe(calls) // (no more asking)
    expect(app.progress).toBeNull()
  })

  it('shows "1.2 GB of 2.4 GB read" next to what it is doing, after a couple of seconds', async () => {
    app.project = '/Music/Big Song Project'
    app.working = 'Saving a version'
    app.progress = { done: 1_200_000_000, total: 2_400_000_000, files_done: 90, files: 201, seconds: 4 }
    render(ProjectMain, {})
    expect(screen.getByText('1.2 GB of 2.4 GB read')).toBeTruthy()
    app.progress = { ...app.progress, seconds: 1 }
    await vi.waitFor(() => expect(screen.queryByText(/GB read/)).toBeNull()) // (a quick read shows nothing)
  })
})
