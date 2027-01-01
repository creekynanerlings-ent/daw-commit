<script lang="ts">
  // The Kind choice in front of a new branch's name: Idea, Milestone (with
  // the milestone list), Edit or None. A "/" typed in the name wins.
  import { help } from './hint.svelte'
  import { KINDS, type Kind } from './branchkinds'
  import { app } from './state.svelte'

  let { kind = $bindable('idea'), milestone = $bindable(''), name = '' }: { kind?: Kind; milestone?: string; name?: string } = $props()

  $effect(() => {
    if (kind === 'milestone' && !milestone) milestone = app.milestones[0]?.name ?? ''
  })
  let own = $derived(name.includes('/'))
</script>

<select bind:value={kind} aria-label="Kind of branch" disabled={own}
  use:help={own ? 'The name has its own kind (before the “/”)' : KINDS.find(k => k.kind === kind)?.hint}>
  {#each KINDS as k (k.kind)}<option value={k.kind}>{k.label}</option>{/each}
</select>
{#if kind === 'milestone' && !own}
  <select bind:value={milestone} aria-label="Milestone">
    {#each app.milestones as m (m.name)}<option value={m.name}>{m.name}</option>{/each}
  </select>
{/if}
