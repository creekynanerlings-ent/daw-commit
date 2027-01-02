import { fireEvent, render, screen, waitFor } from '@testing-library/svelte'
import { afterEach, describe, expect, it, vi } from 'vitest'
import VersionTracks from './VersionTracks.svelte'
import { api } from './api'
import { app } from './state.svelte'
import type { Version } from './types'

const ver: Version = { id: 'a'.repeat(64), time: '2026-12-20T10:00:00Z', author: 'Sam', message: 'drop finally hits', parents: [] }

afterEach(() => {
  vi.restoreAllMocks()
  app.project = ''
})

describe('A version’s tracks', () => {
  it('bring one back, or keep both, and say Undo can take it back', async () => {
    app.project = '/p'
    vi.spyOn(app, 'act').mockImplementation(async (_w, fn) => fn() as never)
    const said = vi.spyOn(app, 'discarded').mockImplementation(() => {})
    vi.spyOn(api, 'tracks').mockResolvedValue({ version: ver.id, set: 'Song.als', tracks: [
      { id: '15', name: 'Drums', kind: 'GroupTrack', group: '', here: true },
      { id: '12', name: 'Kick', kind: 'AudioTrack', group: '15', here: true },
      { id: '8', name: 'Pad', kind: 'MidiTrack', group: '', here: false },
    ] })
    vi.spyOn(api, 'blame').mockResolvedValue([])
    const bring = vi.spyOn(api, 'bring').mockResolvedValue({ version: ver.id, set: 'Song.als', tracks: ['Pad'], copy: false, samples: [], can_undo: true })
    render(VersionTracks, { version: ver, set: 'Song.als' })
    expect(await screen.findByText('Pad')).toBeTruthy()
    expect(screen.getByText('not in your song now')).toBeTruthy()
    const buttons = screen.getAllByRole('button', { name: 'Bring back…' })
    await fireEvent.click(buttons[2])
    expect(screen.queryByRole('button', { name: 'Keep both' })).toBeNull() // (it isn't in the song: nothing to keep)
    await fireEvent.click(screen.getByRole('button', { name: 'Bring back' }))
    expect(bring).toHaveBeenCalledWith('/p', ver.id, 'Song.als', '8', false)
    await waitFor(() => expect(said).toHaveBeenCalledWith('Brought back “Pad” from “drop finally hits”'))

    await fireEvent.click(buttons[0])
    expect(screen.getByText(/and its tracks/)).toBeTruthy()
    bring.mockResolvedValue({ version: ver.id, set: 'Song.als', tracks: ['Drums (from drop finally hits)'], copy: true, samples: [], can_undo: true })
    await fireEvent.click(screen.getByRole('button', { name: 'Keep both' }))
    expect(bring).toHaveBeenLastCalledWith('/p', ver.id, 'Song.als', '15', true)
    await waitFor(() => expect(said).toHaveBeenLastCalledWith('Added a copy of “Drums” from “drop finally hits”'))
  })

  it('say which version last changed each, and open it', async () => {
    app.project = '/p'
    vi.spyOn(api, 'tracks').mockResolvedValue({ version: ver.id, set: 'Song.als', tracks: [
      { id: '8', name: 'Pad', kind: 'MidiTrack', group: '', here: true },
      { id: '9', name: 'Bass', kind: 'MidiTrack', group: '', here: true }] })
    const other = 'b'.repeat(64)
    vi.spyOn(api, 'blame').mockResolvedValue([
      { id: '8', name: 'Pad', changed: { version: other, time: '2026-12-18T10:00:00Z', author: 'Sam', title: 'brighter pad' } },
      { id: '9', name: 'Bass', changed: { version: ver.id, time: '2026-12-20T10:00:00Z', author: 'Sam', title: 'drop finally hits' } }])
    const onpick = vi.fn()
    render(VersionTracks, { version: ver, set: 'Song.als', onpick })
    const who = await screen.findByRole('button', { name: /^changed (?!here)/ }) // (when, short; the version's name and who in its help)
    expect(who.getAttribute('aria-description')).toMatch(/Last changed in “brighter pad”, .*, by Sam/)
    await fireEvent.click(who)
    expect(onpick).toHaveBeenCalledWith(other)
    expect((screen.getByRole('button', { name: 'changed here' }) as HTMLButtonElement).disabled).toBe(true)
  })

  it('says when the set can’t be read', async () => {
    app.project = '/p'
    vi.spyOn(api, 'blame').mockResolvedValue([])
    vi.spyOn(api, 'tracks').mockRejectedValue(new Error('Song.als in version aaaa can’t be read as a Live Set'))
    render(VersionTracks, { version: ver, set: 'Song.als' })
    expect(await screen.findByText(/can’t be read as a Live Set/)).toBeTruthy()
  })
})
