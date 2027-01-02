import { render, screen } from '@testing-library/svelte'
import { afterEach, describe, expect, it } from 'vitest'
import LiveHandOff from './LiveHandOff.svelte'
import SaveAdvice from './SaveAdvice.svelte'
import { app, saveAdvice } from './state.svelte'

// what a control says in the help line at the window's foot (hint.svelte.ts)
const help = (t: RegExp) => [...document.querySelectorAll('[aria-description]')].find(e => t.test(e.getAttribute('aria-description') ?? ''))

const marked = () => document.querySelector('.btn.pick')?.textContent

describe('which button to choose when Live asks to save', () => {
  it('is Save for anything that keeps work, Don’t Save for a discard', () => {
    for (const a of ['merge', 'undo', 'switch', 'goto', 'parked']) expect(saveAdvice(a).pick).toBe('save')
    expect(saveAdvice('discard').pick).toBe('dont')
  })

  it('marks that button in a copy of Live’s prompt, naming the set', () => {
    render(SaveAdvice, { action: 'merge', set: 'EEYORE_Mix' })
    expect(marked()).toBe('Save')
    expect(screen.getByText(/When Live asks to save “EEYORE_Mix”, choose/)).toBeTruthy()
    expect(help(/combined with the merge/)).toBeTruthy()
  })

  it('marks Don’t Save for a discard', () => {
    render(SaveAdvice, { action: 'discard', set: 'Song' })
    expect(marked()).toBe('Don’t Save')
  })
})

describe('LiveHandOff', () => {
  afterEach(() => {
    app.asking = null
    app.handoff = null
  })

  it('says what to choose before Continue', () => {
    app.asking = { what: 'Undo', set: 'Song', action: 'undo', answer: () => {} }
    render(LiveHandOff)
    expect(marked()).toBe('Save')
    expect(screen.getByRole('button', { name: 'Continue' })).toBeTruthy()
  })

  it('keeps saying it while Live has its prompt up', () => {
    app.handoff = { action: 'merge', state: 'closing', set: 'Song.als', message: '', ok: false, result: null }
    render(LiveHandOff)
    expect(screen.getByText(/When Live asks/)).toBeTruthy()
    expect(screen.getByText(/“Song”/)).toBeTruthy()
    expect(marked()).toBe('Save')
  })

  it('warns when the window won’t come back, and how to bring it back', () => {
    app.asking = { what: 'Going to that version', set: 'Song', action: 'goto', answer: () => {},
      ahead: { set: 'Song.als', saved_with: 'Ableton Live 12.3.1', live: '12.3.1', older: false, window_gone: true } }
    render(LiveHandOff)
    expect(screen.getByText(/This window closes with the song/)).toBeTruthy()
    expect(help(/Creeky Nanerlings Productions/)).toBeTruthy()
    expect(screen.getByRole('button', { name: /How\?/ })).toBeTruthy()
    expect(screen.queryByText(/Save As…/)).toBeNull()
  })

  it('warns when Live will offer Save As… for a set an older Live saved', () => {
    app.asking = { what: 'Switching', set: 'Song', action: 'switch', answer: () => {},
      ahead: { set: 'Song.als', saved_with: 'Ableton Live 12.3.1', live: '12.4.17', older: true, window_gone: false } }
    render(LiveHandOff)
    expect(screen.getByText(/Live may offer Save As/)).toBeTruthy()
    expect(help(/Live 12\.3\.1, older than your Live 12\.4\.17/)).toBeTruthy()
    expect(screen.queryByText(/This window closes/)).toBeNull()
  })

  it('stops saying it once Live let go of the set', () => {
    app.handoff = { action: 'merge', state: 'working', set: 'Song.als', message: '', ok: false, result: null }
    render(LiveHandOff)
    expect(document.querySelector('.advice')).toBeNull()
  })
})
