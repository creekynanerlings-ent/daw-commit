import { fireEvent, render, screen } from '@testing-library/svelte'
import { describe, expect, it } from 'vitest'
import ChangeList from './ChangeList.svelte'
import type { Change, FileDetails } from './types'

// what a control says in the help line at the window's foot (hint.svelte.ts)
const help = (t: RegExp) => [...document.querySelectorAll('[aria-description]')].find(e => t.test(e.getAttribute('aria-description') ?? ''))

const changes: Change[] = [
  { path: 'Night Bus.als', status: 'modified', set_changes: ['~ AudioTrack "Drums" (id 8)', '    ~ device Compressor: params Threshold'] },
  { path: 'Samples/Recorded/Vocal take.wav', status: 'modified' },
  { path: 'lyrics.txt', status: 'modified' },
]
const details: Record<string, FileDetails> = {
  'Night Bus.als': {
    summary: 'Drums: Compressor tweaked',
    set: ['~ AudioTrack "Drums" (id 8)', '    ~ device Compressor: values Threshold −12 -> −18', '    ~ device Vital (Vst3): plugin state changed (opaque)'],
  },
  'Samples/Recorded/Vocal take.wav': {
    summary: '5.00 s, was 3.00 s · 48 kHz mono · 480 KB, was 529 KB',
    lines: ['5.00 s, was 3.00 s · 48 kHz mono · 480 KB, was 529 KB', 'Used by Vocals in Night Bus.als'],
  },
  'lyrics.txt': { summary: '1 line added', lines: ['+ verse two'] },
}

describe('what changed in each file', () => {
  it('says it in one line on every row, and every row unfolds into the details', async () => {
    render(ChangeList, { changes, details })
    expect(screen.getByText('Drums: Compressor tweaked')).toBeTruthy()
    expect(screen.getByText('1 line added')).toBeTruthy()
    const rows = screen.getAllByRole('button', { name: /What changed|Night Bus|Vocal take|lyrics/ })
      .filter(b => b.classList.contains('toggle'))
    expect(rows).toHaveLength(3)
    for (const r of rows) expect(r.hasAttribute('disabled')).toBe(false)
    await fireEvent.click(rows[0])
    expect(screen.getByText('Compressor: Threshold −12 → −18')).toBeTruthy()
    expect(help(/plug-in's Configure button/)).toBeTruthy()
    await fireEvent.click(rows[1])
    expect(screen.getByText('Used by Vocals in Night Bus.als')).toBeTruthy()
    await fireEvent.click(rows[2])
    expect(screen.getByText('+ verse two')).toBeTruthy()
  })

  it('still unfolds a set when the engine gives no details', async () => {
    render(ChangeList, { changes: [changes[0]] })
    const row = screen.getAllByRole('button').find(b => b.classList.contains('toggle'))!
    await fireEvent.click(row)
    expect(screen.getByText('Compressor: Threshold changed')).toBeTruthy()
  })
})
