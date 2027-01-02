import { fireEvent, render, screen } from '@testing-library/svelte'
import { afterEach, describe, expect, it, vi } from 'vitest'
import HelpLine from './HelpLine.svelte'
import HowLink from './HowLink.svelte'
import { api } from './api'
import { help, hint } from './hint.svelte'
import { overBudget } from '../test-words'

afterEach(() => {
  vi.restoreAllMocks()
  hint.text = ''
})

describe('the help line at the window’s foot', () => {
  it('changes only when the control whose text it shows changes its text', () => {
    const b = document.createElement('button')
    document.body.append(b)
    const a = help(b, '')
    a.update('Copies in the background.') // (nothing pointed at: it stays empty)
    expect(hint.text).toBe('')
    hint.text = 'Another control’s text.'
    a.update('Something new.')
    expect(hint.text).toBe('Another control’s text.')
    a.destroy()
  })

  it('reaches lines of text with the keyboard, and a disabled button’s reason as a tooltip', async () => {
    const p = document.createElement('p')
    const b = document.createElement('button')
    document.body.append(p, b)
    help(p, 'Cancel in Live stops here.')
    expect(p.getAttribute('tabindex')).toBe('0') // (in the Tab order while it has help)
    b.disabled = true
    help(b, 'You’re on this version.')
    expect(b.getAttribute('title')).toBe('You’re on this version.')
    b.disabled = false
    await new Promise(r => setTimeout(r)) // (the change is noticed)
    expect(b.hasAttribute('title')).toBe(false)
  })

  it('shows what the control under the pointer or focus does, and goes when it leaves', async () => {
    render(HelpLine)
    const b = document.createElement('button')
    b.textContent = 'Unlink'
    document.body.append(b)
    const a = help(b, 'Stops syncing this song.')
    expect(b.getAttribute('aria-description')).toBe('Stops syncing this song.') // (screen readers get it too)
    const line = () => document.querySelector('.helpline')?.textContent
    expect(line()).toBe('') // (always there, like Live's Info View: empty until you point at something)
    await fireEvent.pointerEnter(b)
    expect(line()).toBe('Stops syncing this song.')
    await fireEvent.pointerLeave(b)
    expect(line()).toBe('')
    b.focus() // (the keyboard's focus: jsdom counts it as :focus-visible)
    expect(hint.text).toBe('Stops syncing this song.')
    a.update('Something else.')
    expect(hint.text).toBe('Something else.')
    a.destroy()
    expect(hint.text).toBe('')
    b.remove()
  })

  it('“How?” opens the guide at its section, and only the guide', async () => {
    const open = vi.spyOn(api, 'openLink').mockResolvedValue(undefined as never)
    render(HowLink, { section: 'answer-live-when-it-closes-your-song' })
    await fireEvent.click(screen.getByRole('button', { name: 'How? (opens the user guide)' }))
    expect(open).toHaveBeenCalledWith('guide', 'answer-live-when-it-closes-your-song')
  })
})

describe('the word budget', () => {
  const page = (html: string) => {
    const d = document.createElement('div')
    d.innerHTML = html
    return d
  }
  it('fails a long line, and a dialog with too much to read', () => {
    expect(overBudget(page('<p>one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen</p>')))
      .toHaveLength(1)
    const many = Array.from({ length: 9 }, () => '<p>one two three four five</p>').join('')
    expect(overBudget(page(`<div role="dialog">${many}</div>`))).toHaveLength(1)
  })
  it('counts only what shows: not the help line, a closed fold, lists or pictures for screen readers', () => {
    const long = 'one two three four five six seven eight nine ten eleven twelve thirteen fourteen fifteen sixteen'
    expect(overBudget(page(`<p aria-description="${long}">Short</p>`))).toEqual([])
    expect(overBudget(page(`<details><summary>More</summary><p>${long}</p></details>`))).toEqual([])
    expect(overBudget(page(`<p>Short <span class="sr">${long}</span></p>`))).toEqual([])
    const items = Array.from({ length: 20 }, (_, i) => `<li>file number ${i}.als</li>`).join('')
    expect(overBudget(page(`<div role="dialog"><h2>Check</h2><ul>${items}</ul></div>`))).toEqual([])
  })
})
