<script lang="ts">
  // The page in the VST3's window: one project, the one the plugin remembers
  // in the Live set. The first time, it asks which: the project whose set is
  // open in Live, or a folder picked in the system's dialog; a folder not
  // tracked yet can be, there and then.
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

  async function start() {
    await app.loadProjects()
    const bound = await bridge.project()
    if (bound && (await use(bound, false))) return
    await look()
  }

  /** Asks the engine which song Live has open. */
  async function look() {
    const s = await api.liveSong().catch(() => ({ project: '', found: null, untitled: false }))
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
    step = 'choose'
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
          <p class="muted">This is the song open in Live, and it has versions already. The plugin remembers it in the song.</p>
        {:else}
          <h1>Turn on versions for {found.name || name(found.project)}?</h1>
          <p class="muted">{found.project}</p>
          <p class="muted">This is the song open in Live. DAW Commit adds a hidden <code>.r3v</code> folder there, where your versions are kept. The plugin remembers it in the song.</p>
        {/if}
        <div class="buttons">
          <button onclick={() => { found = null; step = 'choose' }}>Not this song…</button>
          <button class="primary" disabled={busy} onclick={() => found && turnOn(found.project)}>{busy ? (found.versions ? 'Opening…' : 'Starting…') : (found.versions ? 'Show versions' : 'Turn on versions')}</button>
        </div>
      {:else if step === 'track'}
        <h1>Turn on versions for {name(pending)}?</h1>
        <p class="muted">{pending}</p>
        <p class="muted">DAW Commit adds a hidden <code>.r3v</code> folder there, where your versions are kept. Then you save your first version from the Changes tab.</p>
        <div class="buttons">
          <button onclick={change}>Back</button>
          <button class="primary" disabled={busy} onclick={track}>{busy ? 'Starting…' : 'Turn on versions'}</button>
        </div>
      {:else}
        <h1>Which project is this?</h1>
        {#if untitled}
          <p class="note">This song isn't saved yet. Save it in Live (⌘S / Ctrl+S), then click <strong>Look again</strong>.</p>
        {/if}
        <p class="muted">Pick the Live project folder this set belongs to (the one with “Ableton Project Info” in it). The plugin remembers it in the set.</p>
        <div class="choices">
          {#if suggested}
            <button class="primary" onclick={() => use(suggested)}>Use {name(suggested)} <span class="faint">(open in Live)</span></button>
          {/if}
          {#if bridge.present}
            <button class:primary={!suggested} onclick={choose}>Choose folder…</button>
          {/if}
          <button onclick={look}>Look again</button>
          {#each app.projects.filter(p => !p.missing && p.path !== suggested) as p}
            <button onclick={() => use(p.path)}>{p.name}{#if p.last}<span class="faint"> · {p.branch} · {ago(p.last.time, app.now)}</span>{/if}</button>
          {/each}
        </div>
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

  .logo {
    width: 28px;
    height: 28px;
    border-radius: 8px;
    background: linear-gradient(135deg, var(--purple-2), var(--purple-5));
    box-shadow: 0 0 0 4px var(--accent-soft);
    margin-bottom: 6px;
  }

  h1 {
    margin: 0;
    font-size: var(--fs-xl);
  }

  p {
    margin: 0;
  }

  .choices,
  .note {
    margin: 4px 0;
    padding: 8px 12px;
    border-radius: 8px;
    background: var(--mod-soft);
    color: var(--text);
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
