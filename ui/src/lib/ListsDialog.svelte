<script lang="ts">
  // ⋯ → Milestones… or Stages…: the milestone tags offered for versions, or
  // the stages offered for tasks, in every song on this computer. Add one,
  // rename it (in every song too), give it any colour, put them in order
  // (drag, or Alt+↑/↓), remove one (versions and tasks keep it), or go back
  // to the usual ones. With Notion's "milestones move the card" on, each
  // milestone can say which Status the song's card moves to.
  import { help } from './hint.svelte'
  import ColorPicker from './ColorPicker.svelte'
  import Modal from './Modal.svelte'
  import { SWATCHES, colorName, ink } from './colors'
  import { app } from './state.svelte'
  import type { ListItem, ListKind } from './types'

  let { kind, onclose }: { kind: ListKind; onclose: () => void } = $props()

  let one = $derived(kind === 'milestones' ? 'milestone' : 'stage')
  let title = $derived(kind === 'milestones' ? 'Milestones' : 'Stages')
  let usual = $derived(kind === 'milestones' ? 'six' : 'five')
  // The Status column of the Music Projects template (a song's card moves to one).
  const STATUSES = ['Idea', 'In progress', 'Session', 'Arrangement', 'Recording/Editing', 'Mixing', 'Mastering', 'Released']

  let items = $derived(app[kind])
  let adding = $state('')
  let renaming = $state('') // the item being renamed
  let newName = $state('')
  let coloring = $state('') // the item whose colour picker is open
  let resetting = $state(false)
  let busy = $state(false)
  let list: HTMLUListElement | undefined = $state()
  let dragged = ''
  let canStatus = $derived(kind === 'milestones' && !!app.notion?.link?.milestones)
  let advanced = $state(false) // Notion's card moves: shown only when asked
  let showStatus = $derived(canStatus && advanced)

  async function run(change: Parameters<typeof app.changeList>[1]) {
    busy = true
    try {
      return await app.changeList(kind, change)
    } finally {
      busy = false
    }
  }

  async function add(e: Event) {
    e.preventDefault()
    const n = adding.trim()
    if (!n) return
    const used = new Set(items.map(x => x.color))
    const color = kind === 'stages' ? SWATCHES.find(c => !used.has(c)) ?? SWATCHES[0] : '#a678ff'
    if (await run({ op: 'add', name: n, color })) adding = ''
  }

  function startRename(x: ListItem) {
    renaming = x.name
    newName = x.name
  }

  async function rename(e: Event, x: ListItem) {
    e.preventDefault()
    const n = newName.trim()
    if (n && n !== x.name) await run({ op: 'rename', name: x.name, to: n })
    renaming = ''
  }

  async function move(x: ListItem, to: number) {
    if (to < 1 || to > items.length) return
    await run({ op: 'move', name: x.name, pos: to })
    // (focus stays on the moved row's name)
    requestAnimationFrame(() => [...(list?.querySelectorAll<HTMLElement>('li') ?? [])]
      .find(li => li.dataset.name === x.name)?.querySelector<HTMLElement>('.name')?.focus())
  }

  function rowKeys(e: KeyboardEvent, x: ListItem, i: number) {
    if (!e.altKey || (e.key !== 'ArrowUp' && e.key !== 'ArrowDown')) return
    e.preventDefault()
    void move(x, e.key === 'ArrowUp' ? i : i + 2)
  }

  function drop(i: number) {
    const x = items.find(y => y.name === dragged)
    dragged = ''
    if (x) void move(x, i + 1)
  }

  async function setStatus(x: ListItem, v: string) {
    await run({ op: 'status', name: x.name, status: v === '__auto' ? null : v })
  }
</script>

<Modal label={title} {onclose} width={560}>
  <h2>{title}</h2>
  <!-- While a colour picker is open, it has the dialog to itself (with its
       item's row): in a short plug-in window it would sit below the edge. -->
  {#if !coloring}
  <p class="muted small" use:help={'Every song on this computer shares them.'}>
    {kind === 'milestones' ? 'Offered when you mark a version.' : 'Offered for tasks.'}
  </p>

  <form class="add" onsubmit={add}>
    <input aria-label="New {one}" placeholder={kind === 'milestones' ? 'A new milestone, e.g. “Vocals done”' : 'A new stage, e.g. “Sound design”'}
      maxlength="40" bind:value={adding} disabled={busy} data-autofocus />
    <button type="submit" class="primary" disabled={busy || !adding.trim()}>Add</button>
  </form>
  {#if kind === 'stages' && adding.includes(',') && app.notion?.link}
    <p class="faint small warn" use:help={'Tasks with this stage will have no Task Type in Notion.'}>Notion can’t take a comma here.</p>
  {/if}
  {/if}

  <ul class="list" aria-label={title} bind:this={list}>
    {#each items as x, i (x.name)}
      {#if !coloring || coloring === x.name}
      <li data-name={x.name} ondragover={e => e.preventDefault()} ondrop={() => drop(i)}>
        <div class="row">
          <span class="grip" draggable="true" aria-hidden="true" title="Drag to move it"
            ondragstart={() => (dragged = x.name)}>⠿</span>
          <button class="dot" style:background={x.color} aria-label="Colour of “{x.name}”: {colorName(x.color)}"
            aria-expanded={coloring === x.name} disabled={busy}
            onclick={() => (coloring = coloring === x.name ? '' : x.name)}></button>
          {#if renaming === x.name}
            <form class="rename" onsubmit={e => rename(e, x)}>
              <!-- svelte-ignore a11y_autofocus -->
              <input aria-label="New name for “{x.name}”" maxlength="40" bind:value={newName} autofocus
                onkeydown={e => { if (e.key === 'Escape') { e.stopPropagation(); renaming = '' } }} />
              <button type="submit" class="primary" disabled={busy || !newName.trim()}>Rename</button>
              <button type="button" class="ghost" onclick={() => (renaming = '')}>Cancel</button>
            </form>
          {:else}
            <button class="name" style:--c={ink(x.color, app.dark)} use:help={'Rename it (Alt+↑/↓ moves it)'}
              aria-label="{x.name}: rename it, or Alt+↑/↓ to move it" onkeydown={e => rowKeys(e, x, i)}
              onclick={() => startRename(x)}><span class="chip">{x.name}</span></button>
            {#if showStatus}
              <select class="status small" aria-label="Notion: where “{x.name}” moves the song’s card" disabled={busy}
                value={x.status === undefined ? '__auto' : x.status}
                onchange={e => setStatus(x, (e.currentTarget as HTMLSelectElement).value)}>
                <option value="__auto">As the template says</option>
                <option value="">Doesn’t move the card</option>
                {#each STATUSES as st}<option value={st}>Moves the card to {st}</option>{/each}
                {#if x.status && !STATUSES.includes(x.status)}<option value={x.status}>Moves the card to {x.status}</option>{/if}
              </select>
            {/if}
            <button class="ghost tool" disabled={busy} aria-label="Remove the {one} “{x.name}”"
              onclick={() => run({ op: 'remove', name: x.name, pos: i + 1 })}>Remove</button>
          {/if}
        </div>
        {#if coloring === x.name}
          <ColorPicker value={x.color} label="Colour of “{x.name}”" onclose={() => (coloring = '')}
            onpick={c => { coloring = ''; void run({ op: 'color', name: x.name, color: c }) }} />
        {/if}
      </li>
      {/if}
    {/each}
  </ul>
  {#if !coloring && canStatus}
    <button class="ghost tiny" aria-expanded={advanced} onclick={() => (advanced = !advanced)}>
      {advanced ? 'Hide Advanced' : 'Advanced: where each milestone moves the song’s Notion card'}</button>
  {/if}
  {#if !coloring}
  <p class="faint small" use:help={kind === 'milestones'
      ? 'Renaming one renames it on every version marked with it, in every song. Removing one keeps it on those versions as a plain tag.'
      : 'Renaming one renames it on every task with it, in every song. Removing one leaves the tasks’ stages as they are.'}>
    Changes here apply to every song.</p>

  <div class="foot">
    {#if resetting}
      <span class="small">Go back to the usual {usual}? Your own {kind} leave the list.</span>
      <button class="ghost" onclick={() => (resetting = false)}>Keep mine</button>
      <button class="danger" disabled={busy} onclick={async () => { resetting = false; await run({ op: 'reset' }) }}>Reset</button>
    {:else}
      <button class="ghost" onclick={() => (resetting = true)}>Reset to the usual {usual}</button>
      <span class="spacer"></span>
      <button class="primary" onclick={onclose}>Done</button>
    {/if}
  </div>
  {/if}
</Modal>

<style>
  h2 {
    margin: 0 0 6px;
  }

  .add,
  .rename {
    display: flex;
    gap: 8px;
    margin: 12px 0;
  }

  .rename {
    margin: 0;
    flex: 1;
  }

  .add input,
  .rename input {
    flex: 1;
    min-width: 0;
  }

  .warn {
    margin: -6px 0 10px;
  }

  .list {
    list-style: none;
    margin: 0;
    padding: 4px;
    background: var(--panel);
    border: 1px solid var(--line);
    border-radius: var(--r-lg);
  }

  li + li {
    border-top: 1px solid var(--line-soft);
  }

  .row {
    display: flex;
    align-items: center;
    gap: 8px;
    min-height: 40px;
    padding: 2px 6px;
  }

  .grip {
    color: var(--faint);
    cursor: grab;
    user-select: none;
  }

  .dot {
    width: 24px;
    height: 24px;
    min-height: 24px;
    padding: 0;
    border-radius: 50%;
    border: 2px solid var(--line-strong);
    flex: none;
  }

  .name {
    background: none;
    border: none;
    padding: 2px;
    margin-right: auto;
    min-height: 24px;
    cursor: text;
  }

  .chip {
    display: inline-block;
    border-radius: 999px;
    padding: 2px 10px;
    border: 1px solid var(--c);
    color: var(--c);
    background: color-mix(in srgb, var(--c) 14%, transparent);
  }

  .status {
    max-width: 190px;
  }

  .tool {
    color: var(--faint);
  }

  .foot {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-top: 12px;
    flex-wrap: wrap;
  }

  .spacer {
    flex: 1;
  }
</style>
