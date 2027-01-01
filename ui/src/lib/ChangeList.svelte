<script lang="ts">
  // The files changed since the version the project is on, each with one
  // line saying what changed; a row unfolds into the details.
  import { help } from './hint.svelte'
  import FileDetails from './FileDetails.svelte'
  import FileHistory from './FileHistory.svelte'
  import SetChanges from './SetChanges.svelte'
  import { STATUS_WORD, WEIGHT_LABEL } from './format'
  import type { Change, FileDetails as Details } from './types'

  let { changes, details = {}, ondiscard }: {
    changes: Change[]; details?: Record<string, Details>; ondiscard?: (c: Change) => void
  } = $props()
  let open = $state<Record<string, boolean>>({})
  let historyOf = $state('') // the file whose earlier versions show

</script>

<ul class="changes">
  {#each changes as c (c.path)}
    {@const d = details[c.path]}
    {@const more = d ? !!(d.set?.length || d.lines?.length) : !!c.set_changes?.length}
    <li>
      <div class="row">
        <button
          class="ghost toggle"
          disabled={!more}
          aria-expanded={more ? !!open[c.path] : undefined}
          onclick={() => (open[c.path] = !open[c.path])}
          title={more ? 'What changed in it' : ''}>
          <span class="chev" class:on={open[c.path]}>{more ? '›' : ''}</span>
          <span class="letter {c.status}">{STATUS_WORD[c.status] ?? c.status}</span>
          <span class="what">
            <span class="path">
              {#if c.from}<span class="faint">{c.from} → </span>{/if}{c.path}
              {#if c.live}<span class="faint live" use:help={'The Live that last saved it'}>· saved with {c.live.replace(/^Ableton /, '')}</span>{/if}
            </span>
            {#if d?.summary}<span class="summary muted">{d.summary}</span>{/if}
          </span>
        </button>
        {#if c.weight}
          <span class="weight {c.weight}" use:help={'The biggest kind of change in the set'}>{WEIGHT_LABEL[c.weight]}</span>
        {/if}
        {#if c.status !== 'added' && c.status !== 'untracked'}
          <button class="ghost hist" aria-expanded={historyOf === c.path} use:help={'The versions that changed this file'}
            onclick={() => (historyOf = historyOf === c.path ? '' : c.path)}>History</button>
        {/if}
        {#if ondiscard}
          <button class="ghost discard" title="Throw this change away" onclick={() => ondiscard(c)}>Discard</button>
        {/if}
      </div>
      {#if more && open[c.path]}
        <div class="detail">
          {#if d}<FileDetails details={d} />{:else}<SetChanges lines={c.set_changes} />{/if}
        </div>
      {/if}
      {#if historyOf === c.path}
        <FileHistory path={c.from || c.path} />
      {/if}
    </li>
  {/each}
</ul>

<style>
  .live {
    margin-left: 6px;
    font-size: var(--fs-xs);
  }

  .hist {
    font-size: var(--fs-xs);
    padding: 2px 6px;
  }

  .changes {
    list-style: none;
    margin: 0;
    padding: 0;
  }

  li + li {
    border-top: 1px solid var(--line-soft);
  }

  .row {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 4px 6px;
  }

  .toggle {
    flex: 1;
    min-width: 0;
    display: flex;
    align-items: center;
    gap: 8px;
    text-align: left;
    padding: 3px 4px;
  }

  .toggle:disabled {
    opacity: 1;
  }

  .chev {
    width: 10px;
    color: var(--faint);
    transition: transform .12s;
  }

  .chev.on {
    transform: rotate(90deg);
  }

  .letter {
    font-size: var(--fs-xs);
    font-weight: 600;
    min-width: 62px;
    padding: 1px 6px;
    text-align: center;
    border-radius: 999px;
  }

  .added { color: var(--add); background: var(--add-soft); }
  .deleted { color: var(--del); background: var(--del-soft); }
  .modified, .renamed { color: var(--mod); background: var(--mod-soft); }
  .untracked { color: var(--faint); background: var(--panel-3); }

  .what {
    min-width: 0;
    display: flex;
    flex-direction: column;
    gap: 1px;
  }

  .path,
  .summary {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .summary {
    font-size: var(--fs-xs);
  }

  .weight {
    font-size: var(--fs-xs);
    padding: 1px 7px;
    border-radius: 10px;
    background: var(--accent-soft);
    color: var(--accent-text);
    white-space: nowrap;
  }

  .weight.noise,
  .weight.tidy {
    background: var(--panel-3);
    color: var(--muted);
  }

  /* Shown when the row is pointed at or tabbed into. Hidden with opacity,
     not visibility, so keyboards and screen readers can still reach it. */
  .discard {
    font-size: var(--fs-xs);
    color: var(--faint);
    opacity: 0;
  }

  .row:hover .discard,
  .row:focus-within .discard {
    opacity: 1;
  }

  .detail {
    padding: 2px 10px 10px 46px;
  }
</style>
