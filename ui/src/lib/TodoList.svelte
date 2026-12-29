<script lang="ts">
  // A version's to-dos: tick them off, add more, remove them. Each change
  // goes to the engine (dcm todo) and the history is read again.
  import { api } from './api'
  import { app } from './state.svelte'
  import type { Todo } from './types'

  let {
    version,
    todos = [],
    openOnly = false,
    canAdd = true,
  }: { version: string; todos?: Todo[]; openOnly?: boolean; canAdd?: boolean } = $props()

  let text = $state('')
  let busy = $state(false)

  // (numbered as the engine counts them, from 1, before any are left out)
  let rows = $derived(todos.map((t, i) => ({ ...t, n: i + 1 })).filter(t => !openOnly || !t.done))

  async function run(op: 'add' | 'done' | 'undone' | 'remove', arg: string) {
    busy = true
    try {
      await app.act('Saving the to-dos', () => api.todo(app.project, version, op, arg))
    } catch {
      /* (said in a toast) */
    } finally {
      busy = false
    }
  }

  async function add(e: Event) {
    e.preventDefault()
    const t = text.trim()
    if (!t || busy) return
    await run('add', t)
    text = ''
  }
</script>

<div class="todos">
  {#if rows.length}
    <ul>
      {#each rows as t (t.n + ':' + t.text)}
        <li class:done={t.done}>
          <label>
            <input type="checkbox" checked={t.done} disabled={busy || !!app.working}
              onchange={() => run(t.done ? 'undone' : 'done', String(t.n))} />
            <span>{t.text}</span>
          </label>
          <button class="ghost tiny" aria-label="Remove the to-do “{t.text}”" disabled={busy || !!app.working}
            onclick={() => run('remove', String(t.n))}>×</button>
        </li>
      {/each}
    </ul>
  {/if}
  {#if canAdd}
    <form onsubmit={add}>
      <input aria-label="New to-do" placeholder="Add a to-do, e.g. “kick too loud in the drop”" bind:value={text}
        disabled={busy || !!app.working} />
      <button type="submit" disabled={busy || !!app.working || !text.trim()}>Add</button>
    </form>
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

  form {
    display: grid;
    grid-template-columns: 1fr auto;
    gap: 6px;
  }

  .tiny {
    font-size: var(--fs-sm);
    padding: 0 7px;
  }
</style>
