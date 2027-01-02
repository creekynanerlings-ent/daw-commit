import { fireEvent, render, screen } from '@testing-library/svelte'
import { describe, expect, it, vi } from 'vitest'
import ChangeList from './ChangeList.svelte'
import CommitBox from './CommitBox.svelte'
import SetChanges from './SetChanges.svelte'

describe('ChangeList', () => {
  const changes = [
    { path: 'Song.als', status: 'modified' as const, weight: 'arrangement' as const,
      set_changes: ['~ AudioTrack "Drums" (id 8)', '    + device Reverb'] },
    { path: 'Samples/new.wav', status: 'added' as const },
    { path: 'b.wav', status: 'renamed' as const, from: 'a.wav' },
  ]

  it('lists files with their kind of change, and unfolds a set', async () => {
    render(ChangeList, { changes })
    expect(screen.getByText('Song.als')).toBeTruthy()
    expect(screen.getByText('arrangement')).toBeTruthy()
    expect(screen.getByText('a.wav →', { exact: false })).toBeTruthy()
    expect(screen.getAllByText('Changed').length).toBeGreaterThan(0) // (words, not letters)
    expect(screen.getByText('Moved')).toBeTruthy()
    expect(screen.queryByText('Reverb added')).toBeNull()
    await fireEvent.click(screen.getByText('Song.als'))
    expect(screen.getByText('Reverb added')).toBeTruthy()
    expect(screen.getByText('Drums (audio track)')).toBeTruthy()
  })

  it('offers to discard each change', async () => {
    const ondiscard = vi.fn()
    render(ChangeList, { changes, ondiscard })
    await fireEvent.click(screen.getAllByText('Discard')[1])
    expect(ondiscard).toHaveBeenCalledWith(changes[1])
  })
})

describe('CommitBox', () => {
  it('commits a title and details, then clears them', async () => {
    const oncommit = vi.fn(async () => {})
    render(CommitBox, { oncommit })
    const button = screen.getByRole('button', { name: 'Save version' }) as HTMLButtonElement
    expect(button.disabled).toBe(true)
    await fireEvent.input(screen.getByLabelText('What changed'), { target: { value: ' New groove ' } })
    await fireEvent.click(screen.getByRole('button', { name: /Details, next task, milestone/ })) // (folded until asked for)
    await fireEvent.input(screen.getByLabelText('Details'), { target: { value: 'Swing 58%' } })
    await fireEvent.input(screen.getByLabelText('What to try next'), { target: { value: ' a new bridge ' } })
    expect(button.disabled).toBe(false)
    await fireEvent.click(button)
    expect(oncommit).toHaveBeenCalledWith('New groove', 'Swing 58%', 'a new bridge', '')
    expect((screen.getByLabelText('What changed') as HTMLInputElement).value).toBe('')
    expect(screen.queryByLabelText('What to try next')).toBeNull() // (cleared, and folded again)
  })

  it('marks the version with a milestone when one is picked, then clears it', async () => {
    const oncommit = vi.fn(async () => {})
    render(CommitBox, { oncommit })
    await fireEvent.input(screen.getByLabelText('What changed'), { target: { value: 'Sent it' } })
    await fireEvent.click(screen.getByRole('button', { name: /Details, next task, milestone/ })) // (folded until asked for)
    const demo = screen.getByRole('button', { name: /Demo/ })
    await fireEvent.click(demo)
    expect(demo.getAttribute('aria-pressed')).toBe('true')
    await fireEvent.click(screen.getByRole('button', { name: 'Save version' }))
    expect(oncommit).toHaveBeenCalledWith('Sent it', '', '', 'Demo')
    await fireEvent.click(screen.getByRole('button', { name: /Details, next task, milestone/ })) // (folded until asked for)
    expect(screen.getByRole('button', { name: /Demo/ }).getAttribute('aria-pressed')).toBe('false')
  })

  it('keeps the text when the commit fails', async () => {
    const oncommit = vi.fn(async () => { throw new Error('busy') })
    render(CommitBox, { oncommit, compact: true })
    expect(screen.queryByLabelText('Details')).toBeNull()
    await fireEvent.input(screen.getByLabelText('What changed'), { target: { value: 'x' } })
    await fireEvent.click(screen.getByRole('button', { name: 'Save version' }))
    expect((screen.getByLabelText('What changed') as HTMLInputElement).value).toBe('x')
  })

  it('does nothing while disabled', async () => {
    const oncommit = vi.fn(async () => {})
    render(CommitBox, { oncommit, disabled: true })
    expect((screen.getByLabelText('What changed') as HTMLInputElement).disabled).toBe(true)
  })
})

describe('SetChanges', () => {
  it('nests a track\'s changes under it', () => {
    const { container } = render(SetChanges, { lines: ['+ MidiTrack "Bass" (id 3)', '    devices: (none)'] })
    expect(container.querySelector('li > span.add')?.textContent).toBe('NewBass (MIDI track)')
    expect(container.querySelector('ul ul li')?.textContent).toBe('No devices')
  })
})
