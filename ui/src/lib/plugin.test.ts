import { fireEvent, render, screen, waitFor } from '@testing-library/svelte'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { setFetch } from './api'
import { bridge } from './bridge'
import PluginView from './PluginView.svelte'
import { AppState } from './state.svelte'

type Route = (url: URL, body: any) => [number, any]

function serve(routes: Record<string, Route>) {
  const calls: { path: string; body: any }[] = []
  setFetch((async (input: string, init?: RequestInit) => {
    const url = new URL(input, 'http://127.0.0.1:8765')
    const body = init?.body ? JSON.parse(String(init.body)) : null
    calls.push({ path: url.pathname, body })
    const route = routes[url.pathname]
    const [status, result] = route ? route(url, body) : [200, { ok: true, result: {} }]
    return new Response(JSON.stringify(result.ok === false ? result : { ok: true, result }), { status })
  }) as any)
  return calls
}

const STATUS = { project: 'Song', branch: 'main', version: 'abc', on_older_version: false, changes: [] }
const common: Record<string, Route> = {
  '/api/projects': () => [200, { projects: [] }],
  '/api/status': () => [200, STATUS],
  '/api/log': () => [200, { versions: [] }],
  '/api/branches': () => [200, { branches: [] }],
  '/api/live': () => [200, { running: false }],
}

beforeEach(() => {
  history.replaceState(null, '', '/?view=plugin')
})

afterEach(() => {
  delete window.dcmPluginGetProject
  delete window.dcmPluginSetProject
  delete window.dcmPluginChooseFolder
  delete window.dcmPluginStartEngine
  setFetch((...a) => fetch(...a))
})

describe('bridge', () => {
  it('is absent in a browser', async () => {
    expect(bridge.present).toBe(false)
    expect(await bridge.project()).toBe('')
    expect(await bridge.chooseFolder()).toBe('')
    await bridge.setProject('/x') // (nothing to tell)
  })

  it('asks the plugin', async () => {
    window.dcmPluginGetProject = async () => '/Music/Song Project'
    window.dcmPluginSetProject = vi.fn(async () => true)
    window.dcmPluginChooseFolder = async () => '/picked'
    expect(bridge.present).toBe(true)
    expect(await bridge.project()).toBe('/Music/Song Project')
    await bridge.setProject('/y')
    expect(window.dcmPluginSetProject).toHaveBeenCalledWith('/y')
    expect(await bridge.chooseFolder()).toBe('/picked')
  })

  it('prefers the page\'s ?project=', async () => {
    history.replaceState(null, '', '/?view=plugin&project=%2Fa%20b')
    window.dcmPluginGetProject = async () => '/other'
    expect(await bridge.project()).toBe('/a b')
  })
})

describe('PluginView', () => {
  it('opens the project the plugin remembers', async () => {
    window.dcmPluginGetProject = async () => '/Music/Song Project'
    serve({ ...common, '/api/projects': (u, b) => [200, { projects: b ? [{ path: b.path, name: 'Song', missing: false }] : [] }] })
    render(PluginView)
    await waitFor(() => expect(screen.getByRole('tab', { name: /Changes/ })).toBeTruthy())
    await fireEvent.click(screen.getByRole('button', { name: 'More' }))
    await waitFor(() => expect(screen.getByRole('menuitem', { name: 'Change song…' })).toBeTruthy())
  })

  it('asks when the song Live has open isn’t the one the plugin remembers (a copied song)', async () => {
    window.dcmPluginGetProject = async () => '/Music/Song Project'
    serve({ ...common,
      '/api/current': () => [200, { project: '', found: { set: 'Copy.als', project: '/Music/Copy Project' }, untitled: false }],
      '/api/projects': (u, b) => [200, { projects: b ? [{ path: b.path, name: 'Song', missing: false }] : [] }] })
    render(PluginView)
    expect(await screen.findByRole('button', { name: 'Turn on versions' })).toBeTruthy()
    expect(screen.getByText('/Music/Copy Project')).toBeTruthy()
    expect(screen.queryByRole('tab', { name: /Changes/ })).toBeNull() // (not the other song's versions)
  })

  it('opens the remembered song when it’s the one Live has open', async () => {
    window.dcmPluginGetProject = async () => '/Music/Song Project/'
    serve({ ...common,
      '/api/current': () => [200, { project: '/Music/Song Project', found: null, untitled: false }],
      '/api/projects': (u, b) => [200, { projects: b ? [{ path: b.path, name: 'Song', missing: false }] : [] }] })
    render(PluginView)
    await waitFor(() => expect(screen.getByRole('tab', { name: /Changes/ })).toBeTruthy())
  })

  it('suggests the set open in Live, then remembers the choice', async () => {
    window.dcmPluginGetProject = async () => ''
    window.dcmPluginSetProject = vi.fn(async () => true)
    window.dcmPluginChooseFolder = async () => ''
    const calls = serve({
      ...common,
      '/api/current': () => [200, { project: '/Music/Beat Project' }],
      '/api/projects': (u, b) => [200, { projects: b ? [{ path: b.path, name: 'Beat', missing: false }] : [] }],
    })
    render(PluginView)
    const use = await screen.findByRole("button", { name: /Use “Beat”/ })
    expect(screen.getByText('Choose the song’s folder…')).toBeTruthy()
    await fireEvent.click(use)
    await waitFor(() => expect(window.dcmPluginSetProject).toHaveBeenCalledWith('/Music/Beat Project'))
    expect(calls.some(c => c.path === '/api/projects' && c.body?.path === '/Music/Beat Project')).toBe(true)
  })

  it('offers to start tracking a folder that isn\'t yet', async () => {
    window.dcmPluginGetProject = async () => ''
    window.dcmPluginSetProject = vi.fn(async () => true)
    window.dcmPluginChooseFolder = async () => '/Music/New Project'
    const calls = serve({
      ...common,
      '/api/current': () => [200, { project: '' }],
      '/api/projects': (u, b) => {
        if (b && !b.init) return [404, { ok: false, error: { code: 'not_a_project', message: 'not tracked' } }]
        return [200, { projects: b ? [{ path: b.path, name: 'New', missing: false }] : [] }]
      },
    })
    render(PluginView)
    await fireEvent.click(await screen.findByText('Choose the song’s folder…'))
    const start = await screen.findByText('Turn on versions')
    expect(screen.getByText('Turn on versions for New?')).toBeTruthy()
    await fireEvent.click(start)
    await waitFor(() => expect(window.dcmPluginSetProject).toHaveBeenCalledWith('/Music/New Project'))
    expect(calls.some(c => c.body?.init === true)).toBe(true)
  })
})

describe('finding the song Live has open', () => {
  it('offers to turn on versions for the song Live\'s log names, in one click', async () => {
    window.dcmPluginGetProject = async () => ''
    window.dcmPluginSetProject = vi.fn(async () => true)
    window.dcmPluginChooseFolder = async () => ''
    const calls = serve({
      ...common,
      '/api/current': () => [200, { project: '', found: { set: '/Music/Night Bus Project/Night Bus.als', project: '/Music/Night Bus Project' } }],
      '/api/projects': (u, b) => {
        if (b && !b.init) return [404, { ok: false, error: { code: 'not_a_project', message: 'not tracked' } }]
        return [200, { projects: b ? [{ path: b.path, name: 'Night Bus', missing: false }] : [] }]
      },
    })
    render(PluginView)
    expect(await screen.findByText('Turn on versions for Night Bus?')).toBeTruthy()
    expect(screen.getByText('/Music/Night Bus Project')).toBeTruthy()
    await fireEvent.click(screen.getByRole('button', { name: 'Turn on versions' }))
    await waitFor(() => expect(window.dcmPluginSetProject).toHaveBeenCalledWith('/Music/Night Bus Project'))
    expect(calls.some(c => c.body?.init === true && c.body?.path === '/Music/Night Bus Project')).toBe(true)
  })

  it('offers to show the versions of a song that has them, by the name they were given', async () => {
    window.dcmPluginGetProject = async () => ''
    window.dcmPluginSetProject = vi.fn(async () => true)
    window.dcmPluginChooseFolder = async () => ''
    const calls = serve({
      ...common,
      '/api/current': () => [200, { project: '', found: { set: '/Music/Moved/Song.als', project: '/Music/Moved', name: 'Song', versions: true } }],
      '/api/projects': (u, b) => [200, { projects: b ? [{ path: b.path, name: 'Song', missing: false }] : [] }],
    })
    render(PluginView)
    expect(await screen.findByText('Show the versions of Song?')).toBeTruthy()
    expect(screen.queryByRole('button', { name: 'Turn on versions' })).toBeNull()
    await fireEvent.click(screen.getByRole('button', { name: 'Show versions' }))
    await waitFor(() => expect(window.dcmPluginSetProject).toHaveBeenCalledWith('/Music/Moved'))
    expect(calls.some(c => c.body?.init === true)).toBe(false)
  })

  it('does nothing until asked, and Not this song… goes to the picker', async () => {
    window.dcmPluginGetProject = async () => ''
    window.dcmPluginSetProject = vi.fn(async () => true)
    window.dcmPluginChooseFolder = async () => ''
    const calls = serve({
      ...common,
      '/api/current': () => [200, { project: '', found: { set: '/Music/X Project/X.als', project: '/Music/X Project' } }],
    })
    render(PluginView)
    await fireEvent.click(await screen.findByRole('button', { name: 'Not this song…' }))
    expect(await screen.findByText('Which song is this?')).toBeTruthy()
    expect(calls.some(c => c.path === '/api/projects' && c.body)).toBe(false)
    expect(window.dcmPluginSetProject).not.toHaveBeenCalled()
  })

  it('asks to save a song that was never saved, then looks again', async () => {
    window.dcmPluginGetProject = async () => ''
    window.dcmPluginChooseFolder = async () => ''
    let saved = false
    serve({
      ...common,
      '/api/current': () => [200, saved ? { project: '', found: { set: '/M/S Project/S.als', project: '/M/S Project' } } : { project: '', found: null, untitled: true }],
    })
    render(PluginView)
    expect(await screen.findByText(/Save the song in Live first/)).toBeTruthy()
    saved = true
    await fireEvent.click(screen.getByRole('button', { name: 'Look again' }))
    expect(await screen.findByText('Turn on versions for S?')).toBeTruthy()
  })
})

describe('engine stopped', () => {
  it('asks the plugin to start it again, then reads the project', async () => {
    let up = false
    window.dcmPluginGetProject = async () => '/Song'
    window.dcmPluginStartEngine = vi.fn(async () => {
      up = true
      return true
    })
    const answer = (path: string) =>
      new Response(JSON.stringify({ ok: true, result: common[path]?.(new URL(path, 'http://x'), null)[1] ?? {} }))
    setFetch((async (input: string) => {
      if (!up) throw new TypeError('Load failed')
      return answer(new URL(input, 'http://127.0.0.1:8765').pathname)
    }) as any)
    const s = new AppState()
    s.project = '/Song'
    await s.poll()
    expect(s.error?.code).toBe('unreachable')
    expect(window.dcmPluginStartEngine).toHaveBeenCalledTimes(1)
    await waitFor(() => expect(s.status?.branch).toBe('main'), { timeout: 3000 })
    expect(s.error).toBeNull()
    expect(s.reviving).toBe(false)
  })

  it('in a browser just says so', async () => {
    setFetch((async () => {
      throw new TypeError('Load failed')
    }) as any)
    const s = new AppState()
    s.project = '/Song'
    await s.poll()
    expect(s.error?.code).toBe('unreachable')
    expect(s.reviving).toBe(false)
  })
})

describe('error words', () => {
  it('says what to do in the app, not on the command line', async () => {
    const { ApiError } = await import('./api')
    const e = new ApiError(409, {
      code: 'set_open_in_live', set: 'Test Song.als',
      message: 'switching rewrites the project\'s files, but "Test Song.als" is open (or use --force if it is not open)',
      hint: 'ask the user to save and close the set in Live; use --force only if it is not open',
    })
    expect(e.message).toBe('“Test Song” is open in Live.')
    expect(e.hint).toContain('open another set in Live')
    expect(e.message + e.hint).not.toContain('--force')
    const other = new ApiError(500, { code: 'something_else', message: 'as is', hint: 'h' })
    expect([other.message, other.hint]).toEqual(['as is', 'h'])
  })
})

describe('Live has the set open', () => {
  const blocked: Route = () => [423, { ok: false, error: { code: 'set_open_in_live', message: 'x', set: 'Song.als' } }]

  it('in the plug-in: asks, then hands the action to the engine', async () => {
    window.dcmPluginGetProject = async () => '/Song'
    const calls = serve({ ...common, '/api/switch': blocked, '/api/live-action': () => [202, { action: 'switch', state: 'closing', set: 'Song.als', message: '', result: null }] })
    const s = new AppState()
    s.project = '/Song'
    const going = s.act('Switching to main', async () => {
      const { api } = await import('./api')
      return api.switchTo('/Song', 'main')
    }, undefined, { action: 'switch', body: { branch: 'main' } })
    await waitFor(() => expect(s.asking?.set).toBe('Song'))
    s.asking!.answer(true)
    await going
    const sent = calls.find(c => c.path === '/api/live-action')
    expect(sent?.body).toEqual({ project: '/Song', action: 'switch', branch: 'main' })
    expect(s.handoff?.state).toBe('closing')
  })

  it('answering Cancel changes nothing', async () => {
    window.dcmPluginGetProject = async () => '/Song'
    const calls = serve({ ...common, '/api/switch': blocked })
    const s = new AppState()
    s.project = '/Song'
    const { api } = await import('./api')
    const going = s.act('Switching', () => api.switchTo('/Song', 'main'), undefined, { action: 'switch', body: { branch: 'main' } })
    await waitFor(() => expect(s.asking).not.toBeNull())
    s.asking!.answer(false)
    await going
    expect(calls.some(c => c.path === '/api/live-action')).toBe(false)
    expect(s.handoff).toBeNull()
  })

  it('in a browser: says so, no hand-off', async () => {
    serve({ ...common, '/api/switch': blocked })
    const s = new AppState()
    s.project = '/Song'
    const { api } = await import('./api')
    await expect(s.act('Switching', () => api.switchTo('/Song', 'main'), undefined, { action: 'switch', body: { branch: 'main' } })).rejects.toThrow()
    expect(s.asking).toBeNull()
    expect(s.toasts[0].text).toContain('is open in Live')
  })

  it('says how it went when the set is back, once', async () => {
    window.dcmPluginGetProject = async () => '/Song'
    let seen = false
    const calls = serve({
      ...common,
      '/api/live-action': url => {
        if (url.searchParams.get('seen')) seen = true
        return [200, seen ? null : { action: 'switch', state: 'done', set: 'Song.als', message: '', ok: true, result: { ok: true, result: { branch: 'main', to: 'abc', older: false, relinked: [] } } }]
      },
    })
    const s = new AppState()
    await s.open('/Song')
    expect(s.toasts.map(t => t.text)).toContain('Now on main.')
    expect(calls.some(c => c.path === '/api/live-action')).toBe(true)
    await s.followHandOff()
    expect(s.toasts.filter(t => t.text === 'Now on main.')).toHaveLength(1)
  })
})
