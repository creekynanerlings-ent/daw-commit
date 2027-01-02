<script lang="ts">
  // The page in the VST3's window: one project, the one the plugin remembers
  // in the Live set. The first time, it asks which: the project whose set is
  // open in Live, or a folder picked in the system's dialog; a folder not
  // tracked yet can be, there and then.
  import { help } from './hint.svelte'
  import ProjectMain from './ProjectMain.svelte'
  import { ApiError, api } from './api'
  import { bridge } from './bridge'
  import { ago } from './format'
  import { app } from './state.svelte'
  import type { FoundSong } from './types'

  type Step = 'loading' | 'found' | 'choose' | 'track' | 'ready'
  let step = $state<Step>('loading')
  let suggested = $state('') // the project whose set Live has open
  let found = $state<FoundSong | null>(null) // a song not listed yet, where Live's log says it is
  let untitled = $state(false) // Live's song was never saved
  let pending = $state('') // a folder picked, not tracked yet
  let error = $state('')
  let busy = $state(false)

  const name = (p: string) => p.split(/[\\/]/).filter(Boolean).pop()?.replace(/ Project$/, '') ?? p

  $effect(() => {
    start()
  })

  // (a folder named two ways: a trailing slash, or Windows' case)
  const same = (a: string, b: string) => {
    const n = (p: string) => p.replace(/[\\/]+$/, '').replace(/\\/g, '/')
    return n(a) === n(b) || n(a).toLowerCase() === n(b).toLowerCase() && /^[a-z]:/i.test(a)
  }

  async function start() {
    await app.loadProjects()
    const bound = await bridge.project()
    const s = await songInLive()
    // The song the plugin remembers is saved in the set, so a copied song
    // folder (or a version saved before the plugin was told) remembers
    // another song: the one Live has open wins, and it asks.
    const open = s.project || s.found?.project || ''
    if (bound && (!open || same(open, bound)) && (await use(bound, false))) return
    show(s)
  }

  const songInLive = () => api.liveSong().catch(() => ({ project: '', found: null, untitled: false }))

  /** Asks the engine which song Live has open. */
  async function look() {
    show(await songInLive())
  }

  function show(s: Awaited<ReturnType<typeof songInLive>>) {
    suggested = s.project
    found = s.project ? null : (s.found ?? null)
    untitled = !s.project && !found && !!s.untitled
    step = found ? 'found' : 'choose'
  }

  /** Turns on versions for the song Live has open, in one click. */
  async function turnOn(folder: string) {
    busy = true
    error = ''
    try {
      try {
        app.projects = await api.addProject(folder)
      } catch (e) {
        if ((e as ApiError).code !== 'not_a_project') throw e
        app.projects = await api.addProject(folder, true)
      }
      await bridge.setProject(folder)
      await app.open(folder)
      step = 'ready'
    } catch (e) {
      error = (e as ApiError).message
    } finally {
      busy = false
    }
  }

  /** Shows folder as the plugin's project; false when it isn't tracked
   * (then it offers to start). */
  async function use(folder: string, remember = true): Promise<boolean> {
    error = ''
    try {
      app.projects = await api.addProject(folder)
    } catch (e) {
      const err = e as ApiError
      if (err.code === 'not_a_project') {
        pending = folder
        step = 'track'
      } else {
        error = err.message
        step = 'choose'
      }
      return false
    }
    if (remember) await bridge.setProject(folder)
    await app.open(folder)
    step = 'ready'
    return true
  }

  async function choose() {
    const folder = await bridge.chooseFolder()
    if (folder) await use(folder)
  }

  async function track() {
    busy = true
    error = ''
    try {
      app.projects = await api.addProject(pending, true)
      await bridge.setProject(pending)
      await app.open(pending)
      step = 'ready'
    } catch (e) {
      error = (e as ApiError).message
    } finally {
      busy = false
    }
  }

  function change() {
    pending = ''
    void look() // (the song Live has open first, as on the first run)
  }
</script>

<main class="plugin">
  {#if step === 'ready'}
    <ProjectMain onchange={change} />
  {:else if step === 'loading'}
    <p class="muted center">Opening…</p>
  {:else}
    <div class="first">
      <span class="logo" aria-hidden="true"></span>
      {#if step === 'found' && found}
        {#if found.versions}
          <h1>Show the versions of {found.name || name(found.project)}?</h1>
          <p class="muted">{found.project}</p>
          <p class="muted">The song open in Live, with versions already.</p>
        {:else}
          <h1>Turn on versions for {found.name || name(found.project)}?</h1>
          <p class="muted">{found.project}</p>
          <p class="muted" use:help={'DAW Commit adds a hidden .r3v folder there, where your versions are kept. The plugin remembers the song.'}>The song open in Live.</p>
        {/if}
        <div class="buttons">
          <button onclick={() => { found = null; step = 'choose' }}>Not this song…</button>
          <button class="primary" disabled={busy} onclick={() => found && turnOn(found.project)}>{busy ? (found.versions ? 'Opening…' : 'Starting…') : (found.versions ? 'Show versions' : 'Turn on versions')}</button>
        </div>
      {:else if step === 'track'}
        <h1>Turn on versions for {name(pending)}?</h1>
        <p class="muted">{pending}</p>
        <p class="muted" use:help={'DAW Commit adds a hidden .r3v folder there, where your versions are kept.'}>Then save your first version in Changes.</p>
        <div class="buttons">
          <button onclick={change}>Back</button>
          <button class="primary" disabled={busy} onclick={track}>{busy ? 'Starting…' : 'Turn on versions'}</button>
        </div>
      {:else}
        {@const others = app.projects.filter(p => !p.missing && p.path !== suggested)}
        <h1>Which song is this?</h1>
        {#if untitled}
          <p class="note">Save the song in Live first (⌘S / Ctrl+S), then <strong>Look again</strong>.</p>
        {/if}
        <!-- The songs it knows, each one click; finding another folder is the
             quieter way. -->
        <div class="choices">
          {#if suggested}
            <button class="primary song" onclick={() => use(suggested)}>Use “{name(suggested)}”</button>
          {/if}
          {#each others as p}
            <button class="song" class:primary={!suggested && others.length === 1} onclick={() => use(p.path)}>Use “{p.name}”{#if p.last}{" "}<span class="faint small">on {p.branch}, {ago(p.last.time, app.now)}</span>{/if}</button>
          {/each}
        </div>
        <p class="ways">
          {#if bridge.present}
            <button class="ghost" class:primary={!suggested && !others.length} onclick={choose}
              use:help={'The folder with “Ableton Project Info” in it. The plugin remembers it in the set.'}>Choose the song’s folder…</button>
          {/if}
          <button class="ghost" onclick={look} use:help={'Look for the song Live has open again'}>Look again</button>
        </p>
      {/if}
      {#if error}<p class="error">{error}</p>{/if}
    </div>
  {/if}
</main>

<style>
  .plugin {
    padding: 16px 20px;
    height: 100%;
    overflow: auto;
  }

  .center {
    text-align: center;
    margin-top: 20vh;
  }

  .first {
    max-width: 520px;
    margin: 8vh auto 0;
    text-align: center;
    display: grid;
    gap: 6px;
    justify-items: center;
  }

  /* The mark: the round dot of Save version, like Live's record button. */
  .logo {
    width: 22px;
    height: 22px;
    border-radius: 50%;
    background: var(--accent);
    box-shadow: 0 0 0 6px var(--accent-soft);
    margin-bottom: 10px;
  }

  h1 {
    margin: 0;
    font-size: var(--fs-xl);
  }

  p {
    margin: 0;
  }

  .note {
    margin: 4px 0;
    padding: 8px 12px;
    border-radius: 8px;
    background: var(--mod-soft);
    color: var(--text);
  }

  .choices {
    display: grid;
    gap: 8px;
    margin-top: 12px;
    min-width: min(320px, 100%);
  }

  .song {
    font-size: var(--fs-lg);
    padding: 10px 18px;
  }

  .ways {
    display: flex;
    gap: 8px;
    justify-content: center;
    margin-top: 6px;
    font-size: var(--fs-sm);
  }

  .ways .ghost {
    color: var(--muted);
  }

  .buttons {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    justify-content: center;
    margin-top: 10px;
  }

  .error {
    color: var(--danger);
  }
</style>
