<script lang="ts">
  // What changed in the song, the way a musician thinks of it: the sets'
  // tracks, devices and clips (in Live's words), and the samples that came
  // or went. The files themselves are listed under it, folded (ChangeList).
  import SetChanges from './SetChanges.svelte'
  import { AUDIO, STATUS_WORD } from './format'
  import type { Change, FileDetails } from './types'

  let { changes, details = {} }: { changes: Change[]; details?: Record<string, FileDetails> } = $props()

  const base = (p: string) => p.split('/').pop() ?? p
  let sets = $derived(changes
    .filter(c => /\.als$/i.test(c.path))
    .map(c => ({ c, d: details[c.path], lines: details[c.path]?.set ?? c.set_changes ?? [] })))
  let several = $derived(sets.length > 1)
  let samples = $derived(changes.filter(c => AUDIO.test(c.path)))
  const SAMPLE = { added: 'New sample', deleted: 'Sample removed', modified: 'Sample changed', renamed: 'Sample moved', untracked: 'New sample' }

</script>

<div class="song">
  {#each sets as s (s.c.path)}
    {#if several || s.c.status !== 'modified'}
      <p class="set-name"><b>{base(s.c.path)}</b> <span class="muted">{STATUS_WORD[s.c.status]?.toLowerCase() ?? ''}</span></p>
    {/if}
    {#if s.lines.length}
      <SetChanges lines={s.lines} />
    {:else if s.d?.summary}
      <p class="muted only">{s.d.summary}</p>
    {/if}
  {/each}
  {#if samples.length}
    <ul class="samples">
      {#each samples as c (c.path)}
        <li><span class="word {c.status}">{SAMPLE[c.status]}</span>{base(c.path)}
          {#if details[c.path]?.summary}<span class="muted">, {details[c.path].summary}</span>{/if}</li>
      {/each}
    </ul>
  {/if}
</div>

<style>
  .song {
    display: grid;
    gap: 6px;
  }

  .set-name,
  .only {
    margin: 0;
  }

  .samples {
    list-style: none;
    margin: 0;
    padding: 0;
  }

  .samples li {
    padding: 3px 0;
  }

  .word {
    font-weight: 600;
    margin-right: 8px;
  }

  .added, .untracked { color: var(--add); }
  .deleted { color: var(--del); }
  .modified, .renamed { color: var(--mod); }
</style>
