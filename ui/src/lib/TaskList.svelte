<script lang="ts">
  // The song's tasks: one list, the same on every branch and version. Tick
  // them off, add more, rename or remove them; done ones fold away. Each
  // change goes to the engine (dcm task) and the project is read again.
  import { api } from './api'
  import { app } from './state.svelte'
  import type { Task } from './types'

  let { tasks = [] }: { tasks?: Task[] } = $props()

  let text = $state('')
  let busy = $state(false)
  let showDone = $state(false)
  let editing = $state<string | null>(null) // the id of the task being renamed
  let draft = $state('')

  let open = $derived(tasks.filter(t => !t.done))
  let done = $derived(tasks.filter(t => t.done))
  let off = $derived(busy || !!app.working)

  async function run(what: string, op: 'add' | 'done' | 'undo' | 'remove' | 'edit', arg: string, newText = '') {
    busy = true
    try {
      await app.act(what, () => api.task(app.project, op, arg, newText))
      return true
    } catch {
      return false // (said in a toast)
    } finally {
      busy = false
    }
  }

  async function add(e: Event) {
    e.preventDefault()
    const t = text.trim()
    if (!t || off) return
    if (await run('Adding the task', 'add', t)) text = ''
  }

  function startEdit(t: Task) {
    editing = t.id
    draft = t.text
  }

  async function saveEdit(e: Event, t: Task) {
    e.preventDefault()
    const d = draft.trim()
    if (!d || d === t.text) {
      editing = null
      return
    }
    if (await run('Renaming the task', 'edit', t.id, d)) editing = null
  }
</script>

{#snippet row(t: Task)}
  <li class:done={t.done}>
    {#if editing === t.id}
      <form class="edit" onsubmit={e => saveEdit(e, t)}>
        <!-- svelte-ignore a11y_autofocus -->
        <input aria-label="Rename the task “{t.text}”" bind:value={draft} disabled={off} autofocus
          onkeydown={e => { if (e.key === 'Escape') editing = null }} />
        <button type="submit" disabled={off || !draft.trim()}>Save</button>
        <button type="button" class="ghost" onclick={() => (editing = null)}>Cancel</button>
      </form>
    {:else}
      <label>
        <input type="checkbox" checked={t.done} disabled={off}
          onchange={() => run(t.done ? 'Ticking it back' : 'Ticking the task off', t.done ? 'undo' : 'done', t.id)} />
        <span>{t.text}</span>
      </label>
      <button class="ghost tiny" aria-label="Rename the task “{t.text}”" disabled={off} onclick={() => startEdit(t)}>Rename</button>
      <button class="ghost tiny" aria-label="Remove the task “{t.text}”" disabled={off}
        onclick={() => run('Removing the task', 'remove', t.id)}>×</button>
    {/if}
  </li>
{/snippet}

<div class="tasks">
  {#if open.length}
    <ul>
      {#each open as t (t.id)}{@render row(t)}{/each}
    </ul>
  {:else}
    <p class="muted small">{done.length ? 'Everything’s done.' : 'No tasks yet.'} Tasks are for the whole song: they stay the same on every branch and version.</p>
  {/if}
  <form class="add" onsubmit={add}>
    <input aria-label="New task" placeholder="Add a task, e.g. “kick too loud in the drop”" bind:value={text} disabled={off} />
    <button type="submit" disabled={off || !text.trim()}>Add</button>
  </form>
  {#if done.length}
    <button class="ghost tiny fold" aria-expanded={showDone} onclick={() => (showDone = !showDone)}>
      {showDone ? 'Hide' : 'Show'} {done.length} done
    </button>
    {#if showDone}
      <ul class="done-list">
        {#each done as t (t.id)}{@render row(t)}{/each}
      </ul>
    {/if}
  {/if}
</div>

<style>
  ul {
    list-style: none;
    margin: 0 0 6px;
    padding: 0;
    display: grid;
    gap: 2px;
  }

  li {
    display: flex;
    align-items: center;
    gap: 6px;
  }

  label {
    flex: 1;
    display: flex;
    gap: 8px;
    align-items: baseline;
    min-width: 0;
    overflow-wrap: anywhere;
  }

  li.done span {
    color: var(--muted);
    text-decoration: line-through;
  }

  form.add,
  form.edit {
    display: grid;
    grid-template-columns: 1fr auto;
    gap: 6px;
    flex: 1;
  }

  form.edit {
    grid-template-columns: 1fr auto auto;
  }

  .fold {
    margin-top: 6px;
  }

  .done-list {
    margin-top: 4px;
  }

  .tiny {
    font-size: var(--fs-sm);
    padding: 0 7px;
  }

  /* (faint until you point at the task or tab to it: still reachable by keyboard) */
  li > .tiny {
    opacity: 0.45;
  }

  li:hover > .tiny,
  li:focus-within > .tiny {
    opacity: 1;
  }

  .small {
    font-size: var(--fs-sm);
    margin: 0 0 6px;
  }
</style>
