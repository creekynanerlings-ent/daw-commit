import { fireEvent, render, screen, within } from '@testing-library/svelte'
import axe from 'axe-core'
import { afterEach, describe, expect, it, vi } from 'vitest'
import BranchesView from './BranchesView.svelte'
import { api } from './api'
import { clashWith, fullName, groups, slashIn, usedKinds } from './branchkinds'
import { app } from './state.svelte'
import type { Branch } from './types'

const br = (name: string, current = false): Branch => ({ key: name, name, head: 'a'.repeat(64), current }) as Branch
const ms = [{ name: 'Mix', color: '#000' }, { name: 'Master', color: '#000' }] as never

afterEach(() => {
  vi.restoreAllMocks()
  app.branches = []
  app.project = ''
})

describe('Branch kinds', () => {
  it('put the kind in front: Idea, a milestone, or your own', () => {
    expect(fullName('idea', '', 'louder chorus')).toBe('idea/louder chorus')
    expect(fullName('milestone', 'Mix', 'warmer')).toBe('mix/warmer')
    expect(fullName('custom', '', 'take 2', ' Vocals ')).toBe('vocals/take 2')
    expect(fullName('custom', '', 'wild idea', '')).toBe('wild idea') // (an empty Custom kind: just the name)
    expect(fullName('idea', '', '  ')).toBe('')
    expect(slashIn('feat/new_bass')).toMatch(/from the menu/)
    expect(slashIn('x', 'a/b')).toMatch(/from the menu/)
    expect(slashIn('take 2', 'vocals')).toBe('')
  })

  it('offer again the kinds the branches use that the menu lacks', () => {
    expect(usedKinds(['main', 'idea/a', 'mix/b', 'edit/radio', 'Vocals/take 2', 'vocals/take 3'].map(n => br(n)), ms))
      .toEqual(['edit', 'vocals'])
  })

  it('group branches: none first (main on top), Ideas, milestones in their order, Edits, then the rest A–Z', () => {
    const g = groups(['zz/x', 'edit/radio', 'master/loud', 'mix/warmer', 'idea/a', 'radio', 'main', 'feat/bass/sub'].map(n => br(n)), ms)
    expect(g.map(x => x.label)).toEqual(['', 'Ideas', 'Mix', 'Master', 'Edits', 'feat/bass', 'zz'])
    expect(g[0].branches.map(b => b.name)).toEqual(['main', 'radio'])
  })

  it('say before you start one when its name clashes with a branch, as in Git', async () => {
    const bs = [br('main', true), br('idea'), br('mix/warmer')]
    expect(clashWith('idea/louder', bs)).toMatch(/already a branch “idea”/)
    expect(clashWith('mix', bs)).toMatch(/“mix” is the name of a kind/)
    expect(clashWith('edit/radio', bs)).toBe('')
    app.project = '/p'
    app.branches = bs
    render(BranchesView)
    await fireEvent.input(screen.getByRole('textbox', { name: 'New branch name' }), { target: { value: 'louder' } })
    expect(screen.getByText(/already a branch “idea”, so “idea\/louder” can’t be made/)).toBeTruthy()
    expect((screen.getByRole('button', { name: 'Start branch' }) as HTMLButtonElement).disabled).toBe(true)
    await fireEvent.change(screen.getByRole('combobox', { name: 'Kind of branch' }), { target: { value: 'custom' } })
    expect((screen.getByRole('button', { name: 'Start branch' }) as HTMLButtonElement).disabled).toBe(false)
  })

  it('take the kind only from the menu: Custom… has its own box, and a "/" in the name waits', async () => {
    app.project = '/p'
    app.milestones = ms
    app.branches = [br('main', true), br('vocals/take 1')]
    const start = vi.spyOn(api, 'newBranch').mockResolvedValue({} as never)
    vi.spyOn(app, 'act').mockImplementation(async (_w: string, fn: () => Promise<unknown>) => fn() as never)
    render(BranchesView)
    const kind = screen.getByRole('combobox', { name: 'Kind of branch' }) as HTMLSelectElement
    expect([...kind.options].map(o => o.text)).toEqual(['Idea', 'Milestone', 'vocals', 'Custom…'])
    const name = screen.getByRole('textbox', { name: 'New branch name' })
    await fireEvent.input(name, { target: { value: 'feat/bass' } })
    expect(screen.getByText(/Pick the kind from the menu/)).toBeTruthy()
    expect((screen.getByRole('button', { name: 'Start branch' }) as HTMLButtonElement).disabled).toBe(true)
    expect(screen.queryByRole('textbox', { name: 'Your own kind' })).toBeNull()
    await fireEvent.change(kind, { target: { value: 'custom' } })
    await fireEvent.input(screen.getByRole('textbox', { name: 'Your own kind' }), { target: { value: 'Remix' } })
    await fireEvent.input(name, { target: { value: 'club' } })
    expect(screen.getByText('It will be called “remix/club”.')).toBeTruthy()
    await fireEvent.click(screen.getByRole('button', { name: 'Start branch' }))
    expect(start).toHaveBeenCalledWith('/p', 'remix/club')
    await fireEvent.change(kind, { target: { value: 'k:vocals' } })
    expect(screen.queryByRole('textbox', { name: 'Your own kind' })).toBeNull()
    await fireEvent.input(name, { target: { value: 'take 2' } })
    expect(screen.getByText('It will be called “vocals/take 2”.')).toBeTruthy()
  })

  it('start one with a kind, show them by kind, and fold a kind away', async () => {
    app.project = '/p'
    app.milestones = ms
    app.branches = [br('main', true), br('idea/louder chorus'), br('mix/warmer')]
    const start = vi.spyOn(api, 'newBranch').mockResolvedValue({} as never)
    vi.spyOn(app, 'act').mockImplementation(async (_w: string, fn: () => Promise<unknown>) => fn() as never)
    render(BranchesView)
    await fireEvent.change(screen.getByRole('combobox', { name: 'Kind of branch' }), { target: { value: 'milestone' } })
    await fireEvent.input(screen.getByRole('textbox', { name: 'New branch name' }), { target: { value: 'brighter' } })
    expect(screen.getByText('It will be called “mix/brighter”.')).toBeTruthy()
    await fireEvent.click(screen.getByRole('button', { name: 'Start branch' }))
    expect(start).toHaveBeenCalledWith('/p', 'mix/brighter')
    const ideas = screen.getByRole('button', { name: /Ideas 1 branch/ })
    expect(within(screen.getByRole('list', { name: 'Ideas' })).getByText(/idea\/louder chorus/)).toBeTruthy()
    await fireEvent.click(ideas)
    expect(ideas.getAttribute('aria-expanded')).toBe('false')
    expect(screen.queryByRole('list', { name: 'Ideas' })).toBeNull()
    const r = await axe.run(document.body, { rules: { 'color-contrast': { enabled: false }, region: { enabled: false } } })
    expect(r.violations.map(v => v.id)).toEqual([])
  })
})
