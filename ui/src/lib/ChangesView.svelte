<script lang="ts">
  import ChangeList from './ChangeList.svelte'
  import CommitBox from './CommitBox.svelte'
  import TodoList from './TodoList.svelte'
  import { api } from './api'
  import { changeSummary, short } from './format'
  import { app } from './state.svelte'
  import type { Change } from './types'

  let changes = $derived(app.status?.changes ?? [])
  let older = $derived(app.status?.on_older_version ?? false)
  // The version you're on: its open to-dos show here, for when you come back to the song.
  let here = $derived(app.allVersions.concat(app.versions).find(v => v.id === app.status?.version))
  let openTodos = $derived((here?.todos ?? []).filter(t => !t.done).length)

  async function commit(title: string, details: string, next: string) {
    await app.act('Saving a version', () => api.commit(app.project, title, details, [], next), r =>
      r.saved ? `Saved version ${short(r.saved.id)} · ${title}` : 'Nothing changed since the last version')
  }

  // No "Are you sure?" for discards: they can be taken back (Undo in the
  // message), which people read; a question they learn to click through.
  async function discard(c: Change) {
    const r = await app.act('Discarding', () => api.discard(app.project, [c.path]), undefined,
      { action: 'discard', body: { paths: [c.path] } }).catch(() => undefined)
    if (r?.can_undo) app.discarded(`Discarded your changes to ${c.path}`)
    else if (r) app.toast('ok', `Discarded ${c.path}`)
  }

  async function bring(place: string) {
    await app.act('Bringing changes back', () => api.bringParked(app.project, place), () => 'Parked changes are back',
      { action: 'parked', body: { op: 'bring', place } })
  }

  async function dropParked(place: string) {
    const r = await app.act('Discarding parked changes', () => api.discardParked(app.project, place), undefined,
      { action: 'parked', body: { op: 'discard', place } }).catch(() => undefined)
    if (r !== undefined) app.discardedParked(place)
  }
</script>

<section class="view">

  <div class="card">
    <div class="card-head">
      <h2>{changeSummary(changes)}</h2>
      <span class="faint">since {app.status?.version ? short(app.status.version) : 'the start'}</span>
    </div>
    {#if changes.length}
      <ChangeList {changes} ondiscard={discard} />
    {:else}
      <p class="empty muted">Save your set in Live (⌘S / Ctrl+S) and your changes show up here.</p>
    {/if}
  </div>

  {#if here && openTodos}
    <div class="card">
      <h3>To do <span class="faint">· from {short(here.id)}</span></h3>
      <TodoList version={here.id} todos={here.todos} openOnly canAdd={false} />
    </div>
  {/if}

  <div class="card">
    <CommitBox disabled={!changes.length || older || !!app.working} oncommit={commit} />
  </div>

  {#if app.status?.parked?.length}
    <div class="card">
      <h3>Parked changes</h3>
      <p class="muted small">Changes you had when you went to another branch or version: they wait for you there.</p>
      {#each app.status.parked as p (p.branch + '@' + (p.at ?? ''))}
        {@const place = p.at ? `${p.branch}@${p.at}` : p.branch}
        <div class="parked">
          <span>On <b>{p.branch}</b>{p.at ? ` @ ${short(p.at)}` : ''} · {p.files} file{p.files === 1 ? '' : 's'}</span>
          <span class="actions">
            <button onclick={() => bring(place)}>Bring here</button>
            <button class="danger" onclick={() => dropParked(place)}>Discard</button>
          </span>
        </div>
      {/each}
    </div>
  {/if}
</section>

<style>
  .view {
    display: grid;
    gap: 14px;
  }

  .card {
    background: var(--panel);
    border: 1px solid var(--line);
    border-radius: var(--r-lg);
    padding: 12px 14px;
  }

  .card-head {
    display: flex;
    align-items: baseline;
    gap: 10px;
    margin-bottom: 6px;
  }

  h2 {
    font-size: var(--fs-lg);
    margin: 0;
  }

  h3 {
    margin: 0 0 4px;
    font-size: var(--fs);
  }

  .small {
    font-size: var(--fs-sm);
    margin: 0 0 8px;
  }

  .empty {
    margin: 6px 0;
  }

  .parked {
    display: flex;
    justify-content: space-between;
    align-items: center;
    padding: 6px 0;
    border-top: 1px solid var(--line-soft);
  }

  .actions {
    display: flex;
    gap: 6px;
  }
</style>
