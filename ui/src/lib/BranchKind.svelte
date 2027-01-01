<script lang="ts">
  // The Kind choice in front of a new branch's name: Idea, Milestone (with
  // the milestone list), the kinds the song's branches already use, or
  // Custom… with a box for your own. The kind comes only from here: the
  // name itself can't have a "/".
  import { help } from './hint.svelte'
  import { KINDS, usedKinds, type Kind } from './branchkinds'
  import { app } from './state.svelte'

  let { kind = $bindable('idea'), milestone = $bindable(''), custom = $bindable('') }:
    { kind?: Kind; milestone?: string; custom?: string } = $props()

  $effect(() => {
    if (kind === 'milestone' && !milestone) milestone = app.milestones[0]?.name ?? ''
  })
  let used = $derived(usedKinds(app.branches, app.milestones))
  // What the menu shows: a kind in use is its own choice ("k:vocals"); Custom… is the box.
  let choice = $state(kind === 'custom' ? (custom ? `k:${custom}` : 'custom') : kind)
  $effect(() => {
    // (set from outside: after a branch is started, say)
    if (kind !== 'custom' && choice !== kind) choice = kind
  })

  function pick(v: string) {
    choice = v
    if (v.startsWith('k:')) {
      kind = 'custom'
      custom = v.slice(2)
    } else {
      kind = v as Kind
      custom = ''
    }
  }
</script>

<select value={choice} onchange={e => pick(e.currentTarget.value)} aria-label="Kind of branch"
  use:help={choice.startsWith('k:') ? `Your own kind: ${choice.slice(2)}/…` : KINDS.find(k => k.kind === kind)?.hint}>
  {#each KINDS.filter(k => k.kind !== 'custom') as k (k.kind)}<option value={k.kind}>{k.label}</option>{/each}
  {#each used as u (u)}<option value={`k:${u}`}>{u}</option>{/each}
  <option value="custom">Custom…</option>
</select>
{#if kind === 'milestone'}
  <select bind:value={milestone} aria-label="Milestone">
    {#each app.milestones as m (m.name)}<option value={m.name}>{m.name}</option>{/each}
  </select>
{/if}
{#if choice === 'custom'}
  <input class="custom" bind:value={custom} placeholder="Kind, e.g. vocals" aria-label="Your own kind"
    autocapitalize="off" autocorrect="off" spellcheck="false"
    use:help={'In front of the name, as vocals/take 2. Leave it empty for just the name.'} />
{/if}

<style>
  .custom { width: 9rem; flex: 0 0 auto; }
</style>
