<script lang="ts">
  // Saving a version: a title, and details if you like, what to try next
  // (it becomes one of the song's tasks), and a milestone if this is one.
  import { app } from './state.svelte'

  let {
    disabled = false,
    compact = false,
    oncommit,
  }: {
    disabled?: boolean
    compact?: boolean
    oncommit: (title: string, details: string, next: string, milestone?: string) => Promise<unknown>
  } = $props()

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
    } catch {
      /* (said in a toast; the text stays for another try) */
    } finally {
      busy = false
    }
  }
</script>

<form class="commit" class:compact onsubmit={submit}>
  <input
    aria-label="What changed"
    placeholder={compact ? 'What changed? (Enter to save)' : 'What changed? e.g. “new drum groove”'}
    bind:value={title}
    disabled={disabled || busy} />
  {#if !compact}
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
  <button class="primary" type="submit" disabled={disabled || busy || !title.trim()}>
    {busy ? 'Saving…' : 'Save version'}
  </button>
</form>

<style>
  .commit {
    display: grid;
    grid-template-columns: minmax(0, 1fr); /* (not wider than the window: long lines wrap or cut) */
    gap: 8px;
  }

  .commit button {
    justify-self: end;
    min-width: 92px;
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

  .compact {
    grid-template-columns: 1fr auto;
  }
</style>
