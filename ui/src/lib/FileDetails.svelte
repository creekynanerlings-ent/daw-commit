<script lang="ts">
  // What changed in one file, unfolded: a Live Set's changes track by track,
  // or a sample's length and the tracks that play it, a text file's lines,
  // a file's size (the engine's project/details.py says what).
  import SetChanges from './SetChanges.svelte'
  import type { FileDetails } from './types'

  let { details }: { details: FileDetails } = $props()
  let sealed = $derived((details.set ?? []).some(l => l.endsWith(': plugin state changed (opaque)')))
  // (A sample's first line is its summary, shown above already: once is enough.)
  let lines = $derived((details.lines ?? []).filter((l, i) => i > 0 || l !== details.summary))
  const kind = (l: string) => (l.startsWith('+ ') ? 'add' : l.startsWith('− ') ? 'del' : '')
</script>

{#if details.set?.length}
  <SetChanges lines={details.set} />
  {#if sealed}
    <p class="tip faint">
      DAW Commit can't see which settings changed inside a plug-in. To see them here, add them in Live with the
      plug-in's Configure button: they then show with their values.
    </p>
  {/if}
{:else if lines.length}
  <ul class="lines">
    {#each lines as l}
      <li class={kind(l)}>{l}</li>
    {/each}
  </ul>
{/if}

<style>
  .lines {
    list-style: none;
    margin: 0;
    padding: 0;
    font-size: var(--fs-sm);
  }

  .lines li {
    padding: 2px 0;
    overflow-wrap: anywhere;
  }

  .lines .add {
    color: var(--add);
  }

  .lines .del {
    color: var(--del);
  }

  .tip {
    margin: 6px 0 0;
    font-size: var(--fs-xs);
  }
</style>
