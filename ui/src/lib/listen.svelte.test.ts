import { fireEvent, render, screen, waitFor } from '@testing-library/svelte'
import { afterEach, describe, expect, it, vi } from 'vitest'
import AudioPlayer from './AudioPlayer.svelte'
import { api } from './api'
import { listening, peaksOf } from './listen.svelte'

afterEach(() => {
  listening.clear()
  vi.restoreAllMocks()
})

describe('The player', () => {
  it('works out a waveform: the loudest point in each slice, over every channel', () => {
    const l = new Float32Array([0, 0.1, 0, 0, -0.9, 0.2])
    const r = new Float32Array([0, 0, 0.5, 0, 0, 0])
    expect(peaksOf([l, r], 3).map(v => +v.toFixed(2))).toEqual([0.1, 0.5, 0.9])
    expect(peaksOf([new Float32Array(0)], 2)).toEqual([0, 0])
  })

  it('opens A, then B, switches between them at the same point, and keeps at most two', async () => {
    vi.stubGlobal('URL', { ...URL, createObjectURL: vi.fn((b: Blob) => `blob:${b.size}`), revokeObjectURL: vi.fn() })
    const audio = vi.spyOn(api, 'audio').mockImplementation(async (_p, v) => new Blob([v]))
    render(AudioPlayer)
    await listening.add('a'.repeat(64), 'Mix v2', 'Bounces/mix.wav', '/p')
    expect(audio).toHaveBeenCalledWith('/p', 'a'.repeat(64), 'Bounces/mix.wav')
    expect(await screen.findByRole('button', { name: 'Play' })).toBeTruthy()
    await listening.add('b'.repeat(64), 'Mix v3', 'Bounces/mix.wav', '/p')
    const radios = await screen.findAllByRole('radio')
    expect(radios.map(r => r.textContent)).toEqual(['A: Mix v2', 'B: Mix v3'])
    expect(radios[1].getAttribute('aria-checked')).toBe('true')
    const players = document.querySelectorAll('audio')
    Object.defineProperty(players[1], 'currentTime', { value: 12.5, writable: true })
    Object.defineProperty(players[0], 'duration', { value: 60 })
    await fireEvent.click(radios[0])
    expect(listening.on).toBe(0)
    expect(players[0].currentTime).toBe(12.5) // (A from where B was)
    await listening.add('c'.repeat(64), 'Mix v4', 'Bounces/mix.wav', '/p')
    expect(listening.clips.map(c => c.label)).toEqual(['Mix v3', 'Mix v4'])
    vi.unstubAllGlobals()
  })

  it('says why a file can’t be opened', async () => {
    vi.spyOn(api, 'audio').mockRejectedValue(new Error('Bounces/huge.wav is too big to play here (900 MB)'))
    render(AudioPlayer)
    await listening.add('a'.repeat(64), 'Mix', 'Bounces/huge.wav', '/p')
    await waitFor(() => expect(screen.getByText(/too big to play here/)).toBeTruthy())
  })
})
