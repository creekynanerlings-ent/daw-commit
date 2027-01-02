<script lang="ts">
  // The song's tasks: one list, the same on every branch and version. Add at
  // the top; tick a task by clicking anywhere on it; rename it in place;
  // move it by dragging or Alt+↑/↓; give it a stage (Recording, Mixing...).
  // Ticking and removing say so with Undo. Changes go to the engine
  // (dcm task) through app.task, which shows them at once.
  import { help } from './hint.svelte'
  import { fade } from 'svelte/transition'
  import { ago, title } from './format'
  import { app } from './state.svelte'
  import type { Task } from './types'

  let { tasks = [] }: { tasks?: Task[] } = $props()

  let text = $state('')
  let newStage = $state('')
  let showDone = $state(false)
  let editing = $state<string | null>(null) // the id of the task being renamed
  let draft = $state('')
  let filter = $state('') // a stage, or '' for every task
  let dragging = $state<string | null>(null)
  let over = $state<string | null>(null)
  let list: HTMLElement | undefined = $state()

  const still = typeof matchMedia === 'function' && matchMedia('(prefers-reduced-motion: reduce)').matches
  const fadeOut = { duration: still ? 0 : 260 }

  let open = $derived(tasks.filter(t => !t.done))
  let done = $derived(tasks.filter(t => t.done))
  // The stages of the tasks still to do: the filter row shows once there's one.
  let stages = $derived(app.stages.map(x => x.name))
  let used = $derived([...stages.filter(s => open.some(t => t.stage === s)),
    ...[...new Set(open.map(t => t.stage).filter((s): s is string => !!s && !stages.includes(s)))]])
  $effect(() => {
    if (filter && !used.includes(filter)) filter = ''
  })
  let shown = $derived(filter ? open.filter(t => t.stage === filter) : open)
  let shownDone = $derived(filter ? done.filter(t => t.stage === filter) : done)

  const where = (id: string) => tasks.findIndex(t => t.id === id)
  const versionTitle = (id?: string) => {
    if (!id) return ''
    const v = app.allVersions.find(x => x.id === id) ?? app.versions.find(x => x.id === id)
    return v ? title(v.message) || 'a version' : ''
  }
  // A stage's colour, as drawn in this window ("" for a stage that isn't in the list: grey).
  const tint = (s?: string) => app.colorOf('stages', s) || (s ? 'var(--muted)' : null)

  function add(e: Event) {
    e.preventDefault()
    const t = text.trim()
    if (!t) return
    const stage = newStage || filter
    void app.task('add', t, '', stage)
    text = ''
  }

  function tick(t: Task) {
    const op = t.done ? 'undo' : 'done'
    void app.task(op, t.id, '', '', ts => ts.map(x => (x.id === t.id ? { ...x, done: !t.done } : x)))
    if (op === 'done') {
      app.toast('ok', `Done: ${t.text}`, '', {
        label: 'Undo',
        run: () => void app.task('undo', t.id, '', '', ts => ts.map(x => (x.id === t.id ? { ...x, done: false } : x))),
      })
    }
  }

  function remove(t: Task) {
    const at = where(t.id)
    void app.task('remove', t.id, '', '', ts => ts.filter(x => x.id !== t.id))
    app.toast('ok', `Removed: ${t.text}`, '', {
      label: 'Undo',
      run: async () => {
        const back = await app.task('add', t.text, '', t.stage ?? '')
        if (back) await app.task('move', back.id, String(at + 1))
        if (back && t.done) await app.task('done', back.id)
      },
    })
  }

  function startEdit(t: Task) {
    editing = t.id
    draft = t.text
  }

  function saveEdit(e: Event, t: Task) {
    e.preventDefault()
    const d = draft.trim()
    editing = null
    if (d && d !== t.text) void app.task('edit', t.id, d, '', ts => ts.map(x => (x.id === t.id ? { ...x, text: d } : x)))
    void focusTask(t.id)
  }

  function setStage(t: Task, stage: string) {
    void app.task('stage', t.id, stage, '', ts => ts.map(x => (x.id === t.id ? { ...x, stage: stage || undefined } : x)))
  }

  /** Puts task id where `to` is (to: another task's id): before it moving
   * up, after it moving down. */
  function move(id: string, to: string) {
    const from = where(id)
    const dest = where(to)
    if (from < 0 || dest < 0 || from === dest) return
    void app.task('move', id, String(dest + 1), '', ts => {
      const [it] = ts.splice(from, 1)
      ts.splice(dest, 0, it)
      return ts
    })
  }

  async function focusTask(id: string) {
    await new Promise(r => setTimeout(r, 0))
    list?.querySelector<HTMLElement>(`[data-task="${id}"] input[type=checkbox]`)?.focus()
  }

  /** Alt+↑/↓ on a task moves it past the one above or below. */
  function keys(e: KeyboardEvent, t: Task, i: number) {
    if (!e.altKey || (e.key !== 'ArrowUp' && e.key !== 'ArrowDown')) return
    e.preventDefault()
    const next = shown[e.key === 'ArrowUp' ? i - 1 : i + 1]
    if (!next) return
    move(t.id, next.id)
    void focusTask(t.id)
  }

  function drop(e: DragEvent, t: Task) {
    e.preventDefault()
    if (dragging && dragging !== t.id) move(dragging, t.id)
    dragging = over = null
  }

  let sync = $derived(app.notion?.link)
</script>

{#snippet stagePick(t: Task)}
  <select class="chip" class:empty={!t.stage} class:row-tools={!t.stage} style:--c={tint(t.stage)} aria-label="Stage of “{t.text}”"
    value={t.stage ?? ''} onchange={e => setStage(t, (e.currentTarget as HTMLSelectElement).value)}>
    <option value="">{t.stage ? 'No stage' : '+ Stage'}</option>
    {#each stages as s}<option value={s}>{s}</option>{/each}
    {#if t.stage && !stages.includes(t.stage)}<option value={t.stage}>{t.stage}</option>{/if}
  </select>
{/snippet}

{#snippet row(t: Task, i: number)}
  <li data-task={t.id} class:done={t.done} class:over={over === t.id} class:dragging={dragging === t.id}
    out:fade={fadeOut}
    ondragover={e => { if (dragging && !t.done) { e.preventDefault(); over = t.id } }}
    ondragleave={() => { if (over === t.id) over = null }}
    ondrop={e => drop(e, t)}>
    {#if !t.done}
      <span class="grip" draggable="true" aria-hidden="true" use:help={'Drag to move (or Alt+↑/↓)'}
        ondragstart={e => { dragging = t.id; e.dataTransfer?.setData('text/plain', t.text) }}
        ondragend={() => (dragging = over = null)}>⠿</span>
    {/if}
    {#if editing === t.id}
      <form class="edit" onsubmit={e => saveEdit(e, t)}>
        <!-- svelte-ignore a11y_autofocus -->
        <input aria-label="Rename the task “{t.text}”" bind:value={draft} autofocus
          onkeydown={e => { if (e.key === 'Escape') { editing = null; void focusTask(t.id) } }} />
        <button type="submit" class="primary" disabled={!draft.trim()}>Save</button>
        <button type="button" class="ghost" onclick={() => { editing = null; void focusTask(t.id) }}>Cancel</button>
      </form>
    {:else}
      <label class="tick">
        <input type="checkbox" checked={t.done} onchange={() => tick(t)} onkeydown={e => keys(e, t, i)} />
        <span class="words">
          <span class="text">{t.text}</span>
          {#if t.done && versionTitle(t.done_in)}
            <span class="from faint">ticked in <button type="button" class="link" onclick={e => { e.preventDefault(); app.openVersion(t.done_in!) }}>{versionTitle(t.done_in)}</button></span>
          {:else if versionTitle(t.added_in)}
            <span class="from faint">from <button type="button" class="link" onclick={e => { e.preventDefault(); app.openVersion(t.added_in!) }}>{versionTitle(t.added_in)}</button></span>
          {/if}
        </span>
      </label>
      {@render stagePick(t)}
      {#if t.stage && sync?.stages_left_out?.[t.stage]}
        <span class="notin faint small" title="Notion left this stage out: {sync.stages_left_out[t.stage]}"
          aria-label="“{t.stage}” isn't in Notion: {sync.stages_left_out[t.stage]}">Not in Notion</span>
      {/if}
      <span class="tools row-tools">
        <button class="ghost tiny" aria-label="Rename the task “{t.text}”" onclick={() => startEdit(t)}>Rename</button>
        <button class="ghost tiny" aria-label="Remove the task “{t.text}”" onclick={() => remove(t)}>Remove</button>
      </span>
    {/if}
  </li>
{/snippet}

<div class="tasks">
  {#if sync}
    <p class="sync faint" role="status">
      {#if app.notionSyncing}Syncing with Notion…
      {:else if sync.last_error}<span class="warn">Notion: {sync.last_error.message}</span>
      {:else if sync.synced_at}Synced with Notion, {ago(sync.synced_at, app.now)}
      {:else}Linked to Notion{/if}
      {#if app.notion?.waiting}<span>, {app.notion.waiting} waiting to send</span>{/if}
      <button class="ghost tiny" disabled={app.notionSyncing} onclick={() => app.syncNotion()}>Sync now</button>
    </p>
  {/if}

  <form class="add" onsubmit={add}>
    <input aria-label="New task" placeholder="Add a task, e.g. “kick too loud in the drop”" bind:value={text} />
    {#if app.tasks.length}
      <!-- (stages come in once there's a task: a first task is just words) -->
      <select class="chip" class:empty={!newStage} style:--c={tint(newStage)} aria-label="Stage for the new task" bind:value={newStage}>
        <option value="">{filter ? `Stage: ${filter}` : '+ Stage'}</option>
        {#each stages as s}<option value={s}>{s}</option>{/each}
      </select>
    {/if}
    <button type="submit" class="primary" disabled={!text.trim()}>Add</button>
  </form>

  {#if used.length}
    <div class="filter" role="radiogroup" aria-label="Show tasks for">
      <button role="radio" aria-checked={!filter} class:picked={!filter} onclick={() => (filter = '')}>All <span class="n">{open.length}</span></button>
      {#each used as s}
        {@const n = open.filter(t => t.stage === s).length}
        <button role="radio" aria-checked={filter === s} style:--c={tint(s)} class:picked={filter === s}
          onclick={() => (filter = s)}><span class="dot" aria-hidden="true"></span>{s} <span class="n">{n}</span></button>
      {/each}
    </div>
  {/if}

  {#if shown.length}
    <ul class="list" aria-label="To do" bind:this={list}>
      {#each shown as t, i (t.id)}{@render row(t, i)}{/each}
    </ul>
    <p class="hint faint" use:help={'Drag ⠿, or press Alt+↑/↓, to move a task.'}>Click a task to tick it off.</p>
  {:else if filter}
    <p class="empty muted">Nothing left to do for {filter}.</p>
  {:else if done.length}
    <p class="empty muted">Everything’s done. Add what’s next above.</p>
  {:else}
    <div class="empty">
      <p class="lead">No tasks yet</p>
      <p class="muted" use:help={'Tasks are for the whole song: the same on every branch and version.'}>Add what’s left to do, like “re-record verse 2”.</p>
    </div>
  {/if}

  {#if shownDone.length}
    <button class="ghost tiny fold" aria-expanded={showDone} onclick={() => (showDone = !showDone)}>
      {showDone ? 'Hide' : 'Show'} {shownDone.length} done
    </button>
    {#if showDone}
      <ul class="list done-list" aria-label="Done">
        {#each shownDone as t, i (t.id)}{@render row(t, i)}{/each}
      </ul>
    {/if}
  {/if}
</div>

<style>
  .notin {
    white-space: nowrap;
  }

  .tasks {
    display: grid;
    grid-template-columns: minmax(0, 1fr); /* (not wider than the window: long lines wrap or cut) */
    gap: 8px;
    align-content: start;
  }

  .sync {
    display: flex;
    align-items: center;
    gap: 6px;
    flex-wrap: wrap;
    margin: 0;
    font-size: var(--fs-sm);
  }

  .warn {
    color: var(--warn);
  }

  form.add {
    display: grid;
    grid-template-columns: 1fr auto auto;
    gap: 8px;
  }

  .filter {
    display: flex;
    flex-wrap: wrap;
    gap: 4px;
  }

  .filter button {
    border-radius: 999px;
    padding: 2px 10px;
    font-size: var(--fs-sm);
    display: inline-flex;
    align-items: center;
    gap: 5px;
    color: var(--muted);
  }

  .filter button.picked {
    color: var(--text);
    border-color: var(--accent);
    background: var(--accent-soft);
  }

  .filter .n {
    color: var(--faint);
    font-variant-numeric: tabular-nums;
  }

  .dot {
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--c);
  }

  .list {
    list-style: none;
    margin: 0;
    padding: 0;
    border-top: 1px solid var(--line);
    border-bottom: 1px solid var(--line);
  }

  li {
    display: flex;
    align-items: center;
    gap: 8px;
    padding: 4px 6px;
    border-radius: var(--r);
    min-height: 40px;
  }

  li + li {
    border-top: 1px solid var(--line-soft);
  }

  li:hover {
    background: var(--panel-2);
  }

  li.over {
    box-shadow: inset 0 2px 0 var(--accent);
  }

  li.dragging {
    opacity: 0.5;
  }

  .grip {
    cursor: grab;
    color: var(--faint);
    width: 14px;
    text-align: center;
    user-select: none;
    opacity: 0.5;
  }

  li:hover .grip {
    opacity: 1;
  }

  .tick {
    flex: 1;
    min-width: 0;
    display: flex;
    align-items: center;
    gap: 10px;
    cursor: pointer;
    padding: 4px 0;
  }

  .tick input {
    width: 20px;
    height: 20px;
    flex: none;
    margin: 2px;
    accent-color: var(--accent);
    cursor: pointer;
  }

  .words {
    display: grid;
    min-width: 0;
  }

  .text {
    overflow-wrap: anywhere;
  }

  .from {
    font-size: var(--fs-xs);
  }

  .link {
    border: none;
    background: none;
    padding: 0;
    color: var(--accent-text);
    text-decoration: underline;
    text-underline-offset: 2px;
    font-size: inherit;
  }

  li.done .text {
    color: var(--muted);
    text-decoration: line-through;
  }

  .chip {
    border-radius: 999px;
    padding: 2px 8px;
    font-size: var(--fs-xs);
    min-height: 24px;
    border: 1px solid var(--c, var(--line-input));
    color: var(--c, var(--muted));
    background: transparent;
    background: color-mix(in srgb, var(--c, transparent) 14%, transparent);
    cursor: pointer;
    max-width: 120px;
  }

  .chip.empty {
    border-style: dashed;
    border-color: var(--line-strong);
  }

  /* (quiet until you point at the task or tab to it, still readable: the
     faint colour meets 4.5:1 in both themes) */
  li .chip.empty,
  .tools button {
    color: var(--faint);
  }

  li:hover .chip.empty,
  li:focus-within .chip.empty,
  li:hover .tools button,
  li:focus-within .tools button {
    color: var(--text);
  }

  .tools {
    display: flex;
    gap: 2px;
  }

  .tiny {
    font-size: var(--fs-sm);
    padding: 3px 8px;
    min-height: 24px;
  }

  form.edit {
    flex: 1;
    display: grid;
    grid-template-columns: 1fr auto auto;
    gap: 6px;
  }

  .fold {
    justify-self: start;
  }

  .hint {
    margin: 0;
    font-size: var(--fs-xs);
  }

  .empty {
    margin: 4px 2px;
  }

  .empty p {
    margin: 0 0 4px;
    max-width: 60ch;
  }

  .lead {
    font-weight: 600;
    font-size: var(--fs-lg);
  }

  @media (max-width: 600px) {
    .tools button {
      padding: 3px 6px;
    }

    .from {
      display: none;
    }
  }
</style>
