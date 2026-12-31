import { fireEvent, render, screen, within } from '@testing-library/svelte'
import axe from 'axe-core'
import { afterEach, describe, expect, it, vi } from 'vitest'
import BranchesView from './BranchesView.svelte'
import { api } from './api'
import { clashWith, fullName, groups } from './branchkinds'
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
  it('put the kind in front, unless the name has its own', () => {
    expect(fullName('idea', '', 'louder chorus')).toBe('idea/louder chorus')
    expect(fullName('milestone', 'Mix', 'warmer')).toBe('mix/warmer')
    expect(fullName('edit', '', 'radio')).toBe('edit/radio')
    expect(fullName('none', '', 'wild idea')).toBe('wild idea')
    expect(fullName('idea', '', 'feat/new_bass')).toBe('feat/new_bass')
    expect(fullName('idea', '', '  ')).toBe('')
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
    await fireEvent.change(screen.getByRole('combobox', { name: 'Kind of branch' }), { target: { value: 'edit' } })
    expect((screen.getByRole('button', { name: 'Start branch' }) as HTMLButtonElement).disabled).toBe(false)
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
