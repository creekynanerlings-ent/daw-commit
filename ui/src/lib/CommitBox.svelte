<script lang="ts">
  // Saving a version: one line, what changed, and Save version. Details,
  // what to try next (it becomes one of the song's tasks) and a milestone
  // are one click away (More), so a quick save is just a line and Enter.
  import type { Snippet } from 'svelte'
  import { app } from './state.svelte'

  let {
    disabled = false,
    compact = false,
    oncommit,
    where,
  }: {
    disabled?: boolean
    compact?: boolean
    oncommit: (title: string, details: string, next: string, milestone?: string) => Promise<unknown>
    where?: Snippet // under the line: which branch it saves on
  } = $props()

  let more = $state(false)

  let title = $state('')
  let details = $state('')
  let next = $state('')
  let milestone = $state('') // the milestone this version is, if any
  let busy = $state(false)

  async function submit(e: Event) {
    e.preventDefault()
    if (!title.trim() || busy || disabled) return
    busy = true
    try {
      await oncommit(title.trim(), details.trim(), next.trim(), milestone)
      title = ''
      details = ''
      next = ''
      milestone = ''
      more = false
    } catch {
      /* (said in a toast; the text stays for another try) */
    } finally {
      busy = false
    }
  }
</script>

<form class="commit" class:compact onsubmit={submit}>
  <div class="line">
    <input
      aria-label="What changed"
      placeholder={compact ? 'What changed? (Enter to save)' : 'What changed? e.g. “new drum groove”'}
      bind:value={title}
      disabled={disabled || busy} />
    <button class="primary save" type="submit" disabled={disabled || busy || !title.trim()}>
      <span class="rec" aria-hidden="true"></span>{busy ? 'Saving…' : 'Save version'}
    </button>
  </div>
  {#if !compact}
    <div class="under">
      <button type="button" class="ghost tiny fold" aria-expanded={more} onclick={() => (more = !more)}>
        {more ? '−' : '+'} Details, next task, milestone</button>
      {#if where}<span class="where">{@render where()}</span>{/if}
    </div>
  {/if}
  {#if !compact && more}
    <textarea aria-label="Details" placeholder="Details (optional)" rows="2" bind:value={details} disabled={disabled || busy}></textarea>
    <input aria-label="What to try next" placeholder="What to try next? (optional: it becomes a task)" bind:value={next}
      disabled={disabled || busy} />
    {#if app.milestones.length}
      <div class="milestones" role="group" aria-label="Milestone (optional)">
        <span class="faint small">Milestone:</span>
        {#each app.milestones as m (m.name)}
          <button type="button" class="ghost tiny pick" class:on={milestone === m.name} aria-pressed={milestone === m.name}
            style:--c={app.colorOf('milestones', m.name) || null} disabled={disabled || busy}
            onclick={() => (milestone = milestone === m.name ? '' : m.name)}>⚑ {m.name}</button>
        {/each}
      </div>
    {/if}
  {/if}
</form>

<style>
  .commit {
    display: grid;
    grid-template-columns: minmax(0, 1fr); /* (not wider than the window: long lines wrap or cut) */
    gap: 8px;
  }

  .line {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    gap: 8px;
  }

  .line input {
    font-size: var(--fs-lg);
    padding: 8px 10px;
  }

  /* The one bold thing: Save version, with a round dot like Live's record
     button. */
  .save {
    display: inline-flex;
    align-items: center;
    gap: 8px;
    padding: 0 16px;
    border-radius: 999px;
    font-size: var(--fs-lg);
  }

  .rec {
    width: .7em;
    height: .7em;
    border-radius: 50%;
    background: currentColor;
  }

  .under {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    align-items: center;
    gap: 4px 12px;
    font-size: var(--fs-sm);
  }

  .fold {
    color: var(--muted);
    padding-left: 0;
  }

  textarea {
    resize: vertical;
  }

  .milestones {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 4px;
  }

  .commit .milestones button {
    justify-self: auto;
    min-width: 0;
  }

  .pick.on {
    background: color-mix(in srgb, var(--c, var(--accent)) 22%, transparent);
    border-color: var(--c, var(--accent-line));
    color: var(--text);
  }

  .compact .save {
    font-size: var(--fs);
    padding: 0 12px;
  }
</style>
