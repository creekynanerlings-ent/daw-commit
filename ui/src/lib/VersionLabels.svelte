<script lang="ts">
  // A version's milestones and tags and its note, in History's details (and
  // the song's tasks ticked while on it). A milestone is a step in the song's
  // life, from the shared list (⋯ → Milestones…); a tag is any word to find
  // the version by, kept with the song.
  // They're kept beside the history, so adding them changes no version.
  import { help } from './hint.svelte'
  import { api } from './api'
  import { app } from './state.svelte'
  import type { Version } from './types'

  // part: the tags (above what the version changed, kept short), or the
  // note and the tasks ticked on it (below it).
  let { version, part = 'tags' }: { version: Version; part?: 'tags' | 'notes' } = $props()

  let all = $derived(version.tags ?? [])
  let marks = $derived(all.filter(t => app.isMilestone(t)))
  let tags = $derived(all.filter(t => !app.isMilestone(t)))
  const has = (s: string) => all.some(t => t.toLowerCase() === s.toLowerCase())
  // The milestones (⋯ → Milestones…), less those this version has.
  let offered = $derived(app.milestones.map(m => m.name).filter(s => !has(s)))
  // The song's own tags already used, less this version's: one click to use again.
  let used = $derived(app.songTags.filter(s => !has(s)))
  let renaming = $state('') // the tag being renamed on this version
  let renamed = $state('')
  let newTag = $state('')
  let note = $state('')
  let editing = $state(false)
  let adding = $state<'' | 'milestone' | 'tag'>('') // which choice is open
  let busy = $state(false)

  $effect(() => {
    void version.id // (another version picked: its note, not the half-typed one)
    note = version.note ?? ''
    editing = false
    adding = ''
    renaming = ''
  })

  async function rename(e: Event, old: string) {
    e.preventDefault()
    const t = renamed.trim()
    if (!t || t === old || busy) {
      renaming = ''
      return
    }
    busy = true
    try {
      await app.act('Renaming the tag', () => api.renameTag(app.project, version.id, old, t))
      renaming = ''
    } catch {
      /* (said in a toast) */
    } finally {
      busy = false
    }
  }

  async function tag(name: string, remove = false) {
    const t = name.trim()
    if (!t || busy) return
    busy = true
    try {
      const what = app.isMilestone(t) ? 'milestone' : 'tag'
      await app.act(remove ? `Removing the ${what}` : `Adding the ${what}`, () => api.tag(app.project, version.id, t, remove))
      if (!remove) {
        newTag = ''
        adding = ''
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
  <div class="chips" role="group" aria-label="Milestones and tags">
    {#each marks as t (t)}
      <span class="milestone" style:--c={app.colorOf('milestones', t) || null}><span class="name">⚑ {t}</span><button class="x"
        aria-label="Remove the milestone {t}" disabled={busy || !!app.working} onclick={() => tag(t, true)}>×</button></span>
    {/each}
    {#each tags as t (t)}
      {#if renaming === t}
        <form class="rename" onsubmit={e => rename(e, t)}>
          <!-- svelte-ignore a11y_autofocus -->
          <input aria-label="New name for the tag {t} on this version" maxlength="40" bind:value={renamed} autofocus
            disabled={busy} onkeydown={e => { if (e.key === 'Escape') { e.stopPropagation(); renaming = '' } }} />
          <button type="submit" class="primary tiny" disabled={busy || !renamed.trim()}>Rename</button>
        </form>
      {:else}
        <span class="tag"><button class="name" use:help={'Rename it on this version'} aria-label="{t}: rename it on this version"
          disabled={busy || !!app.working} onclick={() => { renaming = t; renamed = t }}>{t}</button><button class="x"
          aria-label="Remove the tag {t}" disabled={busy || !!app.working} onclick={() => tag(t, true)}>×</button></span>
      {/if}
    {/each}
    <button class="ghost tiny" aria-expanded={adding === 'milestone'} disabled={!!app.working || !offered.length}
      onclick={() => (adding = adding === 'milestone' ? '' : 'milestone')}
      use:help={"Mark a step in the song's life: Demo, Mix, Master…"}>{adding === 'milestone' ? 'Close' : '+ Milestone'}</button>
    <button class="ghost tiny" aria-expanded={adding === 'tag'} disabled={!!app.working}
      onclick={() => (adding = adding === 'tag' ? '' : 'tag')}
      use:help={'Any word to find this version by, like “mix v3”'}>{adding === 'tag' ? 'Close' : '+ Tag'}</button>
  </div>
  {#if adding === 'milestone'}
    <div class="picker">
      <div class="chips" role="group" aria-label="Milestones">
        {#each offered as s (s)}
          <button class="ghost tiny" style:--c={app.colorOf('milestones', s) || null} disabled={busy || !!app.working}
            onclick={() => tag(s)} title="Mark this version “{s}”">⚑ {s}</button>
        {/each}
      </div>
      <p class="faint small">To add, rename or colour milestones: ⋯ → Milestones…</p>
    </div>
  {:else if adding === 'tag'}
    <div class="picker">
      <form class="row" onsubmit={e => { e.preventDefault(); void tag(newTag) }}>
        <input aria-label="A tag" placeholder="A tag, e.g. “mix v3”" maxlength="40" bind:value={newTag}
          disabled={busy || !!app.working} />
        <button type="submit" disabled={busy || !!app.working || !newTag.trim()}>Tag</button>
      </form>
      {#if used.length}
        <div class="chips" role="group" aria-label="This song's tags">
          {#each used.slice(0, 8) as s (s)}
            <button class="ghost tiny" disabled={busy || !!app.working} onclick={() => tag(s)} title="Tag this version “{s}”">+ {s}</button>
          {/each}
        </div>
      {/if}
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
    padding: 0 2px 0 2px;
    border-radius: 8px;
    background: color-mix(in srgb, var(--c, var(--accent)) 16%, transparent);
    border: 1px solid var(--c, var(--accent-line));
    color: var(--text);
  }


  .rename {
    display: inline-flex;
    gap: 4px;
  }

  .rename input {
    width: 14ch;
  }

  .milestone .name {
    cursor: default;
    padding: 2px 4px 2px 8px;
  }

  .tag {
    display: inline-flex;
    align-items: center;
    gap: 2px;
    padding: 0 2px;
    border-radius: 8px;
    background: var(--panel-3);
    border: 1px solid var(--line);
    color: var(--text);
  }

  .tag .name {
    border: 0;
    background: transparent;
    padding: 0 4px 0 6px;
    min-height: 24px;
    color: var(--text);
    cursor: text;
  }

  .picker .small {
    margin: 0;
  }

  .picker .row + .chips {
    margin: 8px 0 0;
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
