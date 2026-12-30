// Accessibility (axe): every tab of the project, and the ⋯ menu open. (jsdom
// has no layout, so contrast is checked in a real browser, with the
// window's screenshots.)
import { fireEvent, render, screen } from '@testing-library/svelte'
import axe from 'axe-core'
import { afterEach, describe, expect, it, vi } from 'vitest'
import ProjectMain from './ProjectMain.svelte'
import { api } from './api'
import { app } from './state.svelte'
import type { Status, Version } from './types'

const id = (c: string) => c.repeat(64)
const v = (c: string, parents: string[] = []): Version =>
  ({ id: id(c), parents, message: `Take ${c}`, author: 'sam', time: '2026-12-20T15:05:00Z', made_on: 'main' }) as Version

async function problems(): Promise<string[]> {
  const r = await axe.run(document.body, { rules: { 'color-contrast': { enabled: false }, region: { enabled: false } } })
  return r.violations.map(x => `${x.id}: ${x.nodes.map(n => n.target.join(' ')).join(', ')}`)
}

afterEach(() => {
  vi.restoreAllMocks()
  app.status = null
  app.tasks = []
  app.versions = []
  app.branches = []
  app.project = ''
})

describe('accessibility', () => {
  it('finds nothing on any tab, or with the menu open', async () => {
    vi.spyOn(api, 'tags').mockResolvedValue({ tags: [], suggested: [] })
    vi.spyOn(api, 'history').mockResolvedValue({ versions: [], unsummarized: 0 } as never)
    app.project = '/p'
    app.status = { project: 'Song', branch: 'main', version: id('b'), on_older_version: false,
      changes: [{ path: 'Song.als', status: 'modified', set_changes: ['~ MidiTrack "Bass" (id 3)', '    ~ mixer volume: +0.0 dB -> -6.0 dB'] }] } as unknown as Status
    app.versions = [v('b', [id('a')]), v('a')]
    app.branches = [{ key: 'main', name: 'main', head: id('b'), current: true }, { key: 'idea', name: 'idea', head: id('c'), current: false }]
    app.tasks = [{ id: 't-1', text: 'vocals', done: false, stage: 'Recording' }, { id: 't-2', text: 'mix', done: true }]
    render(ProjectMain)
    for (const tab of ['Tasks', 'Changes', 'Branches', 'History']) {
      await fireEvent.click(screen.getByRole('tab', { name: new RegExp(tab) }))
      expect(await problems(), tab).toEqual([])
    }
    await fireEvent.click(screen.getByRole('button', { name: 'More' }))
    await new Promise(r => setTimeout(r, 0))
    expect(await problems(), 'menu').toEqual([])
  })
})
