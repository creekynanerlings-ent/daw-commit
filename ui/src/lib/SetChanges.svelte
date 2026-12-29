<script lang="ts">
  // A Live Set's changes: a line per track (new, removed, changed) with
  // what changed in it underneath, in Live's words (format.plainChange).
  import { groupSetChanges, mark, plainChange } from './format'

  let { lines = [] }: { lines?: string[] } = $props()
  let groups = $derived(groupSetChanges(lines))
  const WORD = { add: 'New', del: 'Removed', mod: 'Changed' }
</script>

<ul class="set">
  {#each groups as g}
    <li>
      <span class="line head {mark(g.head)}"><span class="word">{WORD[mark(g.head)]}</span>{plainChange(g.head)}</span>
      {#if g.details.length}
        <ul>
          {#each g.details as d}
            <li class="line {mark(d)}">{plainChange(d)}</li>
          {/each}
        </ul>
      {/if}
    </li>
  {/each}
</ul>

<style>
  .set,
  .set ul {
    list-style: none;
    margin: 0;
    padding: 0;
  }

  .set > li {
    padding: 3px 0;
  }

  .set ul {
    padding-left: 16px;
    border-left: 1px solid var(--line);
    margin: 3px 0 2px 5px;
  }

  .line {
    font-size: var(--fs-sm);
  }

  .head::before {
    content: none !important;
  }

  .word {
    display: inline-block;
    min-width: 62px;
    font-size: var(--fs-xs);
    font-weight: 600;
  }

  .head.add .word {
    color: var(--add);
  }

  .head.del .word {
    color: var(--del);
  }

  .head.mod .word {
    color: var(--mod);
  }

  .line::before {
    display: inline-block;
    width: 14px;
    font-weight: 700;
  }

  .add::before {
    content: "+";
    color: var(--add);
  }

  .del::before {
    content: "−";
    color: var(--del);
  }

  .mod::before {
    content: "•";
    color: var(--mod);
  }
</style>
