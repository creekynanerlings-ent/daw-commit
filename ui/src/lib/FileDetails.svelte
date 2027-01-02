<script lang="ts">
  // What changed in one file, unfolded: a Live Set's changes track by track,
  // or a sample's length and the tracks that play it, a text file's lines,
  // a file's size (the engine's project/details.py says what).
  import { help } from './hint.svelte'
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
    <p class="tip faint" use:help={"DAW Commit can't see inside a plug-in. Add its settings in Live with the plug-in's Configure button, and they show here with their values."}>
      Plug-in settings: add them with Configure in Live.</p>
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
