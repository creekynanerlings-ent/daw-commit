<script lang="ts">
  // Export: the song's versions, tags, notes, summaries and tasks as a file
  // in Downloads, for a spreadsheet, a notes app or any other tool (the
  // published format: docs/data-format.md). Under Advanced: actions, "when
  // this happens, run this" (a script, or a web address), kept in your own
  // settings, never in the project.
  import { help } from './hint.svelte'
  import Modal from './Modal.svelte'
  import { api } from './api'
  import { app } from './state.svelte'
  import type { Action, ActionsInfo } from './types'

  let { onclose }: { onclose: () => void } = $props()

  const EVENTS: Record<string, string> = {
    'version.saved': 'A version is saved',
    'milestone.tagged': 'A milestone is tagged',
    'task.added': 'A task is added',
    'task.done': 'A task is ticked off',
  }
  const FILES = [
    { format: 'csv', table: 'versions', label: 'Versions', what: 'Every version, as a spreadsheet (CSV)' },
    { format: 'csv', table: 'tasks', label: 'Tasks', what: 'The song’s tasks, as a spreadsheet (CSV)' },
    { format: 'markdown', table: 'versions', label: 'Everything as notes', what: 'Markdown, for Obsidian or a notes app' },
    { format: 'json', table: 'versions', label: 'Everything as data', what: 'JSON, for scripts and apps' },
  ] as const

  let saved = $state('')
  let busy = $state(false)
  let failed = $state('')
  let advanced = $state(false)
  let info = $state<ActionsInfo | null>(null)

  // The add form
  let on = $state<string[]>(['version.saved'])
  let kind = $state<'webhook' | 'run'>('webhook')
  let target = $state('')
  let name = $state('')
  let everyProject = $state(false)
  let tested = $state<Record<string, string>>({})

  async function save(format: string, table: string) {
    busy = true
    failed = ''
    try {
      const r = await api.saveData(app.project, format as 'csv', table as 'versions')
      saved = r.written
    } catch (e) {
      failed = (e as Error).message
    } finally {
      busy = false
    }
  }

  async function loadActions() {
    try {
      info = await api.actions(app.project)
    } catch (e) {
      failed = (e as Error).message
    }
  }

  $effect(() => {
    if (advanced && !info) void loadActions()
  })

  async function add(e: Event) {
    e.preventDefault()
    if (!on.length || !target.trim() || busy) return
    busy = true
    failed = ''
    try {
      await api.addAction(app.project, { on, [kind]: target.trim(), name: name.trim(), all_projects: everyProject })
      target = ''
      name = ''
      await loadActions()
    } catch (err) {
      failed = (err as Error).message
    } finally {
      busy = false
    }
  }

  async function remove(a: Action) {
    busy = true
    try {
      await api.removeAction(app.project, a.id)
      await loadActions()
    } catch (err) {
      failed = (err as Error).message
    } finally {
      busy = false
    }
  }

  async function test(a: Action) {
    tested = { ...tested, [a.id]: 'Trying…' }
    try {
      const r = await api.testAction(app.project, a.id)
      tested = { ...tested, [a.id]: r.ok ? `Worked: ${r.said}` : `Didn’t work: ${r.said}` }
    } catch (err) {
      tested = { ...tested, [a.id]: `Didn’t work: ${(err as Error).message}` }
    }
    void loadActions()
  }

  const fileName = (p: string) => p.split(/[\\/]/).pop()
</script>

<Modal label="Export" {onclose} width={600}>
  <h2>Export</h2>
  <p class="muted small" use:help={"Versions, tags, notes, summaries and tasks, saved as a file in Downloads."}>Saved to Downloads. Nothing is sent.</p>
  <div class="files">
    {#each FILES as f}
      <button disabled={busy} onclick={() => save(f.format, f.table)} use:help={f.what}>
        <b>{f.label}</b>
      </button>
    {/each}
  </div>
  {#if saved}<p class="ok small" role="status">Saved to Downloads: <b>{fileName(saved)}</b></p>{/if}
  {#if failed}<p class="error small" role="alert">{failed}</p>{/if}

  <button class="ghost fold" aria-expanded={advanced} onclick={() => (advanced = !advanced)}>
    {advanced ? '▾' : '▸'} Advanced: when something happens, run this
  </button>
  {#if advanced}
    <section class="advanced">
      <p class="muted small" use:help={"Zapier, Make, Discord, a spreadsheet… by its web address, or a script of yours. Kept in your settings, not the project."}>Send what happens to another app. Nothing is sent until you add one.</p>
      {#if info?.actions.length}
        <ul class="list">
          {#each info.actions as a (a.id)}
            <li>
              <div>
                <b>{a.name || (a.webhook ? 'Send to a web address' : 'Run a script')}</b>
                <span class="faint small">{a.on.map(e => EVENTS[e] ?? e).join(', ')}{a.project === '*' ? ' · every project' : ''}</span>
                <div class="faint small target">{a.webhook ?? a.run}</div>
                {#if tested[a.id]}<div class="small" role="status">{tested[a.id]}</div>{/if}
              </div>
              <span class="row-actions">
                <button class="ghost tiny" disabled={busy} onclick={() => test(a)}>Try it</button>
                <button class="ghost tiny" disabled={busy} aria-label="Remove {a.name || 'this action'}" onclick={() => remove(a)}>Remove</button>
              </span>
            </li>
          {/each}
        </ul>
      {:else if info}
        <p class="faint small">No actions yet.</p>
      {/if}

      <form onsubmit={add}>
        <fieldset>
          <legend class="small">When</legend>
          {#each Object.entries(EVENTS) as [ev, label]}
            <label class="small"><input type="checkbox" value={ev} bind:group={on} /> {label}</label>
          {/each}
        </fieldset>
        <fieldset>
          <legend class="small">Do this</legend>
          <label class="small"><input type="radio" value="webhook" bind:group={kind} /> Send it to a web address</label>
          <label class="small"><input type="radio" value="run" bind:group={kind} /> Run a script on this computer</label>
        </fieldset>
        <input aria-label={kind === 'webhook' ? 'Web address' : 'Script (its full path)'} bind:value={target}
          placeholder={kind === 'webhook' ? 'https://hooks.zapier.com/…' : '/Users/you/scripts/on-save.sh'} />
        <input aria-label="Name (optional)" bind:value={name} placeholder="Name (optional), e.g. “Post to Discord”" />
        <label class="small"><input type="checkbox" bind:checked={everyProject} /> For every song, not only this one</label>
        <button type="submit" class="primary" disabled={busy || !on.length || !target.trim()}>Add</button>
      </form>

      {#if info?.log.length}
        <details>
          <summary class="small">What happened lately</summary>
          <pre class="small">{info.log.slice(-10).join('\n')}</pre>
        </details>
      {/if}
    </section>
  {/if}
  <div class="end"><button onclick={onclose}>Close</button></div>
</Modal>

<style>
  h2 {
    margin: 0 0 6px;
  }

  .files {
    display: grid;
    grid-template-columns: 1fr 1fr;
    gap: 8px;
    margin: 12px 0;
  }

  .files button {
    display: grid;
    gap: 2px;
    text-align: left;
    padding: 10px 12px;
  }

  .fold {
    margin-top: 12px;
    padding-left: 0;
  }

  .advanced {
    display: grid;
    gap: 10px;
    margin-top: 6px;
  }

  .list {
    list-style: none;
    margin: 0;
    padding: 0;
    display: grid;
    gap: 6px;
  }

  .list li {
    display: flex;
    justify-content: space-between;
    gap: 8px;
    padding: 8px 10px;
    border: 1px solid var(--line);
    border-radius: 8px;
  }

  .list span:not(.row-actions) {
    display: block;
  }

  .target {
    overflow-wrap: anywhere;
  }

  .row-actions {
    display: flex;
    gap: 4px;
    align-items: start;
  }

  form {
    display: grid;
    gap: 8px;
  }

  fieldset {
    border: 0;
    margin: 0;
    padding: 0;
    display: flex;
    flex-wrap: wrap;
    gap: 4px 14px;
  }

  legend {
    color: var(--muted);
    margin-bottom: 4px;
    width: 100%;
  }

  form .primary {
    justify-self: start;
  }

  pre {
    white-space: pre-wrap;
    overflow-wrap: anywhere;
    margin: 6px 0 0;
  }

  .end {
    display: flex;
    justify-content: flex-end;
    margin-top: 14px;
  }

  .small {
    font-size: var(--fs-sm);
  }

  .tiny {
    font-size: var(--fs-sm);
    padding: 0 7px;
  }

  .ok {
    color: var(--ok, inherit);
  }
</style>
