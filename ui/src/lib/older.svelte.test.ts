import { fireEvent, render, screen } from '@testing-library/svelte'
import { afterEach, describe, expect, it } from 'vitest'
import BranchesView from './BranchesView.svelte'
import OlderVersionNotice from './OlderVersionNotice.svelte'
import { app } from './state.svelte'
import type { Status } from './types'

// what a control says in the help line at the window's foot (hint.svelte.ts)
const help = (t: RegExp) => [...document.querySelectorAll('[aria-description]')].find(e => t.test(e.getAttribute('aria-description') ?? ''))

function on(older: boolean) {
  app.status = { project: 'Song', branch: 'main', version: 'aaaaaaaaaa', on_older_version: older, changes: [] } as Status
  app.branches = [
    { key: 'main', name: 'main', head: 'bbbbbbbbbb', current: true },
    { key: 'idea', name: 'idea', head: 'cccccccccc', current: false },
  ]
}

describe('on an older version', () => {
  afterEach(() => {
    app.status = null
    app.branches = []
  })

  it('says why merging waits, and offers both ways on', async () => {
    on(true)
    render(OlderVersionNotice)
    expect(screen.getByRole('status').textContent).toMatch(/Listening to/)
    expect(help(/An older version of main\..*merging.*need the latest/)).toBeTruthy()
    expect(screen.getByRole('button', { name: 'Back to latest' })).toBeTruthy()
    await fireEvent.click(screen.getByRole('button', { name: 'Other choices for this version' })) // (the rest in its ⋯)
    await fireEvent.click(await screen.findByRole('menuitem', { name: 'Start a branch from here…' }))
    expect(screen.getByRole('textbox', { name: 'Branch to start from this version' })).toBeTruthy()
  })

  it('greys out Merge and Switch, saying why', () => {
    on(true)
    render(BranchesView)
    const merge = screen.getByRole('button', { name: 'Bring into main' }) as HTMLButtonElement
    expect(merge.disabled).toBe(true)
    expect(merge.title).toMatch(/older version/)
    expect((screen.getByRole('button', { name: 'Switch' }) as HTMLButtonElement).disabled).toBe(true)
  })

  it('leaves them on at the latest version', () => {
    on(false)
    render(BranchesView)
    expect((screen.getByRole('button', { name: 'Bring into main' }) as HTMLButtonElement).disabled).toBe(false)
  })
})
