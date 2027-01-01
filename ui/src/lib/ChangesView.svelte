<script lang="ts">
  import { help } from './hint.svelte'
  import ChangeList from './ChangeList.svelte'
  import CommitBox from './CommitBox.svelte'
  import SongChanges from './SongChanges.svelte'
  import { api } from './api'
  import { short, songChanged, title } from './format'
  import { app } from './state.svelte'
  import type { Change } from './types'

  let changes = $derived(app.status?.changes ?? [])
  let older = $derived(app.status?.on_older_version ?? false)
  // The version you're on, by its name.
  let lastSaved = $derived.by(() => {
    const id = app.status?.version
    const v = id ? (app.versions.find(x => x.id === id) ?? app.allVersions.find(x => x.id === id)) : undefined
    return v ? title(v.message) : id ? short(id) : ''
  })

  // A song with no versions yet: one sentence and one button, not a list of
  // every file as new. After that first save, one line says what comes next.
  let justStarted = $state(false)
  let fresh = $derived(!justStarted && !!app.status && !app.status.version && !app.versions.length)

  async function first() {
    const r = await app.act('Saving the first version', () => api.commit(app.project, 'First version', '', [], ''),
      () => 'Saved your first version').catch(() => undefined)
    if (r?.saved) justStarted = true
  }

  async function commit(title: string, details: string, next: string, milestone = '') {
    justStarted = false
    await app.act('Saving a version', async () => {
      const r = await api.commit(app.project, title, details, [], next)
      if (r.saved && milestone) await api.tag(app.project, r.to, milestone) // (in one step: saved, then marked)
      return r
    }, r => r.saved ? `Saved “${title}”${milestone ? ` as ${milestone}` : ''}` : 'Nothing changed since the last version')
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
  {#if fresh}
    <div class="start">
      <p class="lead">Save the song as it is now, so you can always come back to it.</p>
      <button class="primary save-first" disabled={!!app.working} onclick={first}
        use:help={'Every file in the project folder is kept, as it is now'}><span class="rec" aria-hidden="true"></span>Save first version</button>
    </div>
  {:else}
  {#if justStarted}
    <p class="next" role="status">Change something in Live, press ⌘S, and it shows up here.</p>
  {/if}

  <div class="card">
    <div class="card-head">
      <h2>{changes.length ? 'Changed' : 'No changes'}</h2>
      <span class="faint">since {lastSaved ? `“${lastSaved}”` : 'the start'}</span>
    </div>
    {#if changes.length && songChanged(changes)}
      <!-- The song first, as a musician thinks of it; the files under it. -->
      <SongChanges {changes} details={app.status?.details} />
      <details class="files">
        <summary>{changes.length === 1 ? '1 file' : `${changes.length} files`}</summary>
        <ChangeList {changes} details={app.status?.details} ondiscard={discard} />
      </details>
    {:else if changes.length}
      <ChangeList {changes} details={app.status?.details} ondiscard={discard} />
    {:else}
      <p class="empty muted">Save in Live (⌘S / Ctrl+S) to see changes here.</p>
    {/if}
  </div>

  <div class="card save-card">
    <CommitBox disabled={!changes.length || older || !!app.working} oncommit={commit}>
      {#snippet where()}
        <span class="muted">
          {#if older}On an older version of <b class="branch">{app.branch}</b>{:else}Saving on <b class="branch">{app.branch}</b>{/if}
          <button class="ghost tiny" aria-label="Switch… (opens Branches)" onclick={() => app.jump('branches')}>Switch…</button>
        </span>
      {/snippet}
    </CommitBox>
  </div>

  {#if app.status?.parked?.length}
    <div class="card">
      <h3 use:help={'Changes you had when you went to another branch or version: they wait for you there.'}>Parked changes</h3>
      {#each app.status.parked as p (p.branch + '@' + (p.at ?? ''))}
        {@const place = p.at ? `${p.branch}@${p.at}` : p.branch}
        <div class="parked">
          <span>On <b>{p.branch}</b>{p.at ? ` (an older version)` : ''}, {p.files} file{p.files === 1 ? '' : 's'}</span>
          <span class="actions">
            <button onclick={() => bring(place)}>Bring here</button>
            <button class="danger" onclick={() => dropParked(place)}>Discard</button>
          </span>
        </div>
      {/each}
    </div>
  {/if}
  {/if}
</section>

<style>
  .branch {
    color: var(--accent-text);
    font-weight: 600;
  }

  .view {
    display: grid;
    grid-template-columns: minmax(0, 1fr); /* (not wider than the window: long lines wrap or cut) */
    gap: 14px;
  }

  /* Sections divided by a line, as in Live's browser; only the save line
     sits on a panel, as the thing to do here. */
  .card {
    border-top: 1px solid var(--line);
    padding: 12px 2px 0;
  }

  .card:first-child {
    border-top: 0; /* (the tabs' own line is above it) */
    padding-top: 2px;
  }

  .card.save-card {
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


  .start {
    display: grid;
    justify-items: center;
    gap: 14px;
    text-align: center;
    margin: 10vh auto 0;
    max-width: 420px;
  }

  .lead {
    margin: 0;
    font-size: var(--fs-lg);
  }

  .save-first {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 10px 20px;
    border-radius: 999px;
    font-size: var(--fs-lg);
  }

  .rec {
    width: .7em;
    height: .7em;
    border-radius: 50%;
    background: currentColor;
  }

  .next {
    margin: 0;
    padding: 8px 12px;
    border-radius: var(--r);
    background: var(--accent-soft);
    color: var(--text);
  }

  .files {
    margin-top: 10px;
  }

  .files summary {
    cursor: pointer;
    color: var(--muted);
    font-size: var(--fs-sm);
    padding: 4px 0;
  }

  .empty {
    margin: 6px 0;
  }


  .tiny {
    font-size: var(--fs-sm);
    padding: 2px 8px;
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
