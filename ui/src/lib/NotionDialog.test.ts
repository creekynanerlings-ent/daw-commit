import { fireEvent, render, screen } from '@testing-library/svelte'
import { afterEach, describe, expect, it, vi } from 'vitest'
import NotionDialog from './NotionDialog.svelte'
import { api } from './api'
import { app } from './state.svelte'

// what a control says in the help line at the window's foot (hint.svelte.ts)
const help = (t: RegExp) => [...document.querySelectorAll('[aria-description]')].find(e => t.test(e.getAttribute('aria-description') ?? ''))

const tick = () => new Promise(r => setTimeout(r, 0))
const settle = async () => {
  for (let i = 0; i < 6; i++) await tick()
}

afterEach(() => {
  vi.restoreAllMocks()
  app.project = ''
  app.notion = null
})

describe('NotionDialog', () => {
  it('starts with only Connect with Notion; the token is under Advanced', async () => {
    app.project = '/p'
    vi.spyOn(api, 'notion').mockResolvedValue({ connection: { connected: false } })
    const profiles = vi.spyOn(api, 'notionProfiles').mockResolvedValue({ profiles: [] })
    render(NotionDialog, { onclose: () => {} })
    await settle()
    expect(screen.getByRole('button', { name: 'Connect with Notion' })).toBeTruthy()
    expect(screen.queryByLabelText(/personal access token/)).toBeNull()
    expect(profiles).not.toHaveBeenCalled()
    await fireEvent.click(screen.getByRole('button', { name: /Advanced/ }))
    expect(screen.getByLabelText(/personal access token/)).toBeTruthy()
  })

  it('offers to make Music Projects when it is missing', async () => {
    app.project = '/p'
    vi.spyOn(api, 'notion').mockResolvedValue({ connection: { connected: true, workspace: 'Sam' } })
    const tpl = vi.spyOn(api, 'notionTemplate').mockResolvedValue({ found: false, profile: 'Music Projects' })
    render(NotionDialog, { onclose: () => {} })
    await settle()
    expect(tpl).toHaveBeenCalledWith('/p', false, '')
    tpl.mockResolvedValue({ found: true, made: true, profile: 'Music Projects' })
    vi.spyOn(api, 'notionSongs').mockResolvedValue({ songs: [], suggested: 'SONG' })
    await fireEvent.click(screen.getByRole('button', { name: 'Make Music Projects in Notion' }))
    await settle()
    expect(tpl).toHaveBeenLastCalledWith('/p', true)
  })

  it('suggests the page with the same name, and asks before creating one', async () => {
    app.project = '/p'
    vi.spyOn(api, 'notion').mockResolvedValue({ connection: { connected: true, workspace: 'Sam' } })
    vi.spyOn(api, 'notionTemplate').mockResolvedValue({ found: true, profile: 'Music Projects' })
    const songs = vi.spyOn(api, 'notionSongs').mockResolvedValue({ songs: [], suggested: 'NIGHT BUS' })
    const link = vi.spyOn(api, 'notionLink').mockResolvedValue({
      link: { song: 's', title: 'NIGHT BUS', workspace: 'Sam', profile: 'Music Projects', comments: true, milestones: false },
      sync: { sent: 0, pulled: 0, added: 0, left: 0 },
    })
    vi.spyOn(api, 'tasks').mockResolvedValue([])
    render(NotionDialog, { onclose: () => {} })
    await settle()
    expect(songs).toHaveBeenCalled()
    await fireEvent.click(screen.getByRole('button', { name: 'Create NIGHT BUS…' }))
    expect(link).not.toHaveBeenCalled() // (asked first)
    expect(help(/Status Idea and Project Type Song/)).toBeTruthy()
    await fireEvent.click(screen.getByRole('button', { name: 'Create NIGHT BUS' }))
    await settle()
    expect(link).toHaveBeenCalledWith('/p', '', true, '')
  })

  it('links in one click to the match', async () => {
    app.project = '/p'
    vi.spyOn(api, 'notion').mockResolvedValue({ connection: { connected: true, workspace: 'Sam' } })
    vi.spyOn(api, 'notionTemplate').mockResolvedValue({ found: true, profile: 'Music Projects' })
    vi.spyOn(api, 'notionSongs').mockResolvedValue({
      songs: [{ id: 'p1', title: 'SONG', status: 'Session', match: true }, { id: 'p2', title: 'OTHER', status: 'Idea', match: false }],
      suggested: 'SONG',
    })
    const link = vi.spyOn(api, 'notionLink').mockResolvedValue({ link: undefined, sync: { sent: 0, pulled: 2, added: 2, left: 0 } })
    vi.spyOn(api, 'tasks').mockResolvedValue([])
    render(NotionDialog, { onclose: () => {} })
    await settle()
    await fireEvent.click(screen.getByRole('button', { name: 'Link to SONG' }))
    await settle()
    expect(link).toHaveBeenCalledWith('/p', 'p1', false, '')
  })
})
