<script lang="ts">
  // A version's milestone tags and note, in History's details (and the song's
  // tasks ticked while on it).
  // They're kept beside the history, so adding them changes no version.
  import { api } from './api'
  import { app } from './state.svelte'
  import type { Version } from './types'

  // part: the tags (above what the version changed, kept short), or the
  // note and the tasks ticked on it (below it).
  let { version, suggested = [], part = 'tags' }: { version: Version; suggested?: string[]; part?: 'tags' | 'notes' } = $props()

  let tags = $derived(version.tags ?? [])
  let offered = $derived(suggested.filter(s => !tags.some(t => t.toLowerCase() === s.toLowerCase())))
  let newTag = $state('')
  let note = $state('')
  let editing = $state(false)
  let adding = $state(false) // the tag choices are open
  let busy = $state(false)

  $effect(() => {
    void version.id // (another version picked: its note, not the half-typed one)
    note = version.note ?? ''
    editing = false
    adding = false
  })

  async function tag(name: string, remove = false) {
    const t = name.trim()
    if (!t || busy) return
    busy = true
    try {
      await app.act(remove ? 'Removing the tag' : 'Adding the tag', () => api.tag(app.project, version.id, t, remove))
      if (!remove) {
        newTag = ''
        adding = false
      }
    } catch {
      /* (said in a toast) */
    } finally {
      busy = false
    }
  }

  async function saveNote(e: Event) {
    e.preventDefault()
    busy = true
    try {
      await app.act('Saving the note', () => api.setNote(app.project, version.id, note))
      editing = false
    } catch {
      /* (said in a toast; the text stays) */
    } finally {
      busy = false
    }
  }
</script>

{#if part === 'tags'}
<div class="labels">
  <div class="chips" role="group" aria-label="Milestones">
    {#each tags as t (t)}
      <span class="milestone">{t}<button class="x" aria-label="Remove the tag {t}" disabled={busy || !!app.working}
        onclick={() => tag(t, true)}>×</button></span>
    {/each}
    <button class="ghost tiny" aria-expanded={adding} disabled={!!app.working} onclick={() => (adding = !adding)}
      title="Mark this version as a milestone: Demo, Mix, Master…">{adding ? 'Close' : '+ Tag'}</button>
  </div>
  {#if adding}
    <div class="picker">
      <div class="chips" role="group" aria-label="Suggested tags">
        {#each offered as s (s)}
          <button class="ghost tiny" disabled={busy || !!app.working} onclick={() => tag(s)}
            title="Tag this version “{s}”">+ {s}</button>
        {/each}
      </div>
      <form class="row" onsubmit={e => { e.preventDefault(); void tag(newTag) }}>
        <input aria-label="Your own tag" placeholder="Your own tag, e.g. “mix v3”" maxlength="40" bind:value={newTag}
          disabled={busy || !!app.working} />
        <button type="submit" disabled={busy || !!app.working || !newTag.trim()}>Tag</button>
      </form>
    </div>
  {/if}
</div>
{:else}
<div class="labels">
  <h3>Notes</h3>
  {#if editing}
    <form class="note" onsubmit={saveNote}>
      <textarea aria-label="Notes on this version" rows="3" bind:value={note} disabled={busy}
        placeholder="What works, what doesn't, what you were going for"></textarea>
      <div class="row end">
        <button type="button" class="ghost" disabled={busy}
          onclick={() => { note = version.note ?? ''; editing = false }}>Cancel</button>
        <button type="submit" class="primary" disabled={busy}>Save note</button>
      </div>
    </form>
  {:else if version.note}
    <p class="body">{version.note}</p>
    <button class="ghost tiny" disabled={!!app.working} onclick={() => (editing = true)}>Edit note</button>
  {:else}
    <button class="ghost tiny" disabled={!!app.working} onclick={() => (editing = true)}>Add a note</button>
  {/if}

  {#if version.tasks_done?.length}
    <h3>Tasks ticked off in this version</h3>
    <ul class="ticked">
      {#each version.tasks_done as t}<li>✓ {t}</li>{/each}
    </ul>
  {/if}
</div>
{/if}

<style>
  .ticked {
    list-style: none;
    margin: 0;
    padding: 0;
    color: var(--muted);
  }

  h3 {
    margin: 16px 0 6px;
    font-size: var(--fs);
    color: var(--muted);
  }

  .chips {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
    margin-top: 8px;
  }

  .picker {
    margin-top: 6px;
    padding: 8px 10px 10px;
    border: 1px solid var(--line);
    border-radius: var(--r);
  }

  .picker .chips {
    margin: 0 0 8px;
  }

  .milestone {
    display: inline-flex;
    align-items: center;
    gap: 2px;
    padding: 0 2px 0 8px;
    border-radius: 8px;
    background: var(--accent-soft);
    border: 1px solid var(--accent-line);
    color: var(--text);
  }

  .x {
    border: 0;
    background: transparent;
    padding: 0 5px;
    color: var(--muted);
  }

  .row {
    display: grid;
    grid-template-columns: 1fr auto;
    gap: 6px;
  }

  .row.end {
    display: flex;
    justify-content: flex-end;
    margin-top: 6px;
  }

  .note textarea {
    width: 100%;
    resize: vertical;
  }

  .body {
    white-space: pre-line;
    margin: 0 0 4px;
  }

  .tiny {
    font-size: var(--fs-xs);
    padding: 1px 8px;
  }
</style>
