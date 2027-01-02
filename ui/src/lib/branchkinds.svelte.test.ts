import { fireEvent, render, screen, within } from '@testing-library/svelte'
import axe from 'axe-core'
import { afterEach, describe, expect, it, vi } from 'vitest'
import BranchesView from './BranchesView.svelte'
import { api } from './api'
import { clashWith, fullName, groups, slashIn, usedGroups } from './branchkinds'
import { app } from './state.svelte'
import type { Branch } from './types'

const br = (name: string, current = false): Branch => ({ key: name, name, head: 'a'.repeat(64), current }) as Branch
const ms = [{ name: 'Mix', color: '#000' }, { name: 'Master', color: '#000' }] as never

afterEach(() => {
  vi.restoreAllMocks()
  vi.unstubAllGlobals()
  app.branches = []
  app.project = ''
})

describe('Branch groups', () => {
  it('put the group in front of the name, in the case the song already uses', () => {
    const bs = ['main', 'Vocals/take 1'].map(n => br(n))
    expect(fullName('idea', 'louder chorus')).toBe('idea/louder chorus')
    expect(fullName(' Mix ', 'warmer')).toBe('mix/warmer')
    expect(fullName('vocals', 'take 2', bs)).toBe('Vocals/take 2') // (the same group as “Vocals/take 1”)
    expect(fullName('', 'wild idea')).toBe('wild idea') // (no group: just the name)
    expect(fullName('idea', '  ')).toBe('')
    expect(slashIn('feat/new_bass')).toMatch(/two boxes/)
    expect(slashIn('x', 'a/b')).toMatch(/two boxes/)
    expect(slashIn('take 2', 'vocals')).toBe('')
  })

  it('suggest idea, then the groups the branches use', () => {
    expect(usedGroups(['main', 'mix/b', 'idea/a', 'edit/radio', 'Vocals/take 2', 'vocals/take 3'].map(n => br(n))))
      .toEqual(['idea', 'edit', 'mix', 'Vocals'])
  })

  it('group branches: none first (main on top), Ideas, milestones in their order, Edits, then the rest A–Z', () => {
    const g = groups(['zz/x', 'edit/radio', 'master/loud', 'mix/warmer', 'idea/a', 'radio', 'main', 'feat/bass/sub'].map(n => br(n)), ms)
    expect(g.map(x => x.label)).toEqual(['', 'Ideas', 'Mix', 'Master', 'Edits', 'feat/bass', 'zz'])
    expect(g[0].branches.map(b => b.name)).toEqual(['main', 'radio'])
  })

  it('say before you start one when its name clashes with a branch, as in Git', async () => {
    const bs = [br('main', true), br('idea'), br('mix/warmer')]
    expect(clashWith('idea/louder', bs)).toMatch(/already a branch “idea”/)
    expect(clashWith('mix', bs)).toMatch(/“mix” is the name of a group/)
    expect(clashWith('edit/radio', bs)).toBe('')
    app.project = '/p'
    app.branches = bs
    render(BranchesView)
    await fireEvent.input(screen.getByRole('textbox', { name: 'New branch name' }), { target: { value: 'louder' } })
    expect(screen.getByText(/already a branch “idea”, so “idea\/louder” can’t be made/)).toBeTruthy()
    expect((screen.getByRole('button', { name: 'Start branch' }) as HTMLButtonElement).disabled).toBe(true)
    await fireEvent.input(screen.getByRole('combobox', { name: 'Group' }), { target: { value: '' } })
    expect((screen.getByRole('button', { name: 'Start branch' }) as HTMLButtonElement).disabled).toBe(false)
  })

  it('take the group from its own box: a "/" in the name waits', async () => {
    app.project = '/p'
    app.branches = [br('main', true), br('vocals/take 1')]
    const start = vi.spyOn(api, 'newBranch').mockResolvedValue({} as never)
    vi.spyOn(app, 'act').mockImplementation(async (_w: string, fn: () => Promise<unknown>) => fn() as never)
    const { container } = render(BranchesView)
    const group = screen.getByRole('combobox', { name: 'Group' }) as HTMLInputElement
    expect(group.value).toBe('idea')
    expect([...container.querySelectorAll('datalist option')].map(o => (o as HTMLOptionElement).value)).toEqual(['idea', 'vocals'])
    const name = screen.getByRole('textbox', { name: 'New branch name' })
    await fireEvent.input(name, { target: { value: 'feat/bass' } })
    expect(screen.getByText(/Use the two boxes/)).toBeTruthy()
    expect((screen.getByRole('button', { name: 'Start branch' }) as HTMLButtonElement).disabled).toBe(true)
    await fireEvent.input(group, { target: { value: 'Remix' } })
    await fireEvent.input(name, { target: { value: 'club' } })
    expect(screen.getByText('It will be called “remix/club”.')).toBeTruthy()
    await fireEvent.click(screen.getByRole('button', { name: 'Start branch' }))
    expect(start).toHaveBeenCalledWith('/p', 'remix/club')
  })

  it('start the next branch in the last group used, or in a group from its heading’s +', async () => {
    const kept = new Map<string, string>()
    vi.stubGlobal('localStorage', { getItem: (k: string) => kept.get(k) ?? null, setItem: (k: string, v: string) => kept.set(k, v) })
    app.project = '/p'
    app.branches = [br('main', true), br('vocals/take 1'), br('mix/warmer')]
    vi.spyOn(api, 'newBranch').mockResolvedValue({} as never)
    vi.spyOn(app, 'act').mockImplementation(async (_w: string, fn: () => Promise<unknown>) => fn() as never)
    const first = render(BranchesView)
    const group = () => screen.getByRole('combobox', { name: 'Group' }) as HTMLInputElement
    await fireEvent.input(group(), { target: { value: 'vocals' } })
    await fireEvent.input(screen.getByRole('textbox', { name: 'New branch name' }), { target: { value: 'take 2' } })
    await fireEvent.click(screen.getByRole('button', { name: 'Start branch' }))
    first.unmount()
    render(BranchesView) // (the next time the tab opens)
    expect(group().value).toBe('vocals')
    await fireEvent.click(screen.getByRole('button', { name: 'Start a branch in mix' }))
    expect(group().value).toBe('mix')
    expect(document.activeElement).toBe(screen.getByRole('textbox', { name: 'New branch name' }))
  })

  it('start one with a group, show them by group, and fold a group away', async () => {
    app.project = '/p'
    app.milestones = ms
    app.branches = [br('main', true), br('idea/louder chorus'), br('mix/warmer')]
    const start = vi.spyOn(api, 'newBranch').mockResolvedValue({} as never)
    vi.spyOn(app, 'act').mockImplementation(async (_w: string, fn: () => Promise<unknown>) => fn() as never)
    render(BranchesView)
    await fireEvent.input(screen.getByRole('combobox', { name: 'Group' }), { target: { value: 'mix' } })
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
