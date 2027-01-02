<script lang="ts">
  // The part of a new branch's name before the "/": its group (idea, mix,
  // vocals…), typed, with the groups the song's branches use suggested.
  // Branches with the same group are listed together. Empty: no group.
  import { help } from './hint.svelte'
  import { usedGroups } from './branchkinds'
  import { app } from './state.svelte'

  let { group = $bindable('idea') }: { group?: string } = $props()

  const id = `groups-${Math.random().toString(36).slice(2)}`
  let used = $derived(usedGroups(app.branches))
</script>

<input class="group" bind:value={group} list={id} placeholder="Group" aria-label="Group"
  autocapitalize="off" autocorrect="off" spellcheck="false"
  use:help={'Branches with the same group are listed together: idea, mix, vocals. Leave it empty for none.'} />
<datalist {id}>{#each used as g (g)}<option value={g}></option>{/each}</datalist>
<span class="slash" aria-hidden="true">/</span>

<style>
  .group { width: 8rem; flex: 0 0 auto; }
  .slash { align-self: center; color: var(--faint); }
</style>
