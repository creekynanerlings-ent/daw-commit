<script lang="ts">
  // One project: its header, and the Tasks, Changes, Branches and History
  // tabs, in the order you work: what to do, saving, which idea, looking
  // back. A tab, once opened, stays open behind the others (per song), so
  // it keeps its filters, search, open version and scroll position. The app shows it beside the project list; the plugin shows it
  // alone. Everything that isn't the work itself (Song check, Export,
  // Notion, Refresh, Appearance) is in the header's ⋯ menu.
  import { help } from './hint.svelte'
  import BackupProgress from './BackupProgress.svelte'
  import { ago, bytes } from './format'
  import BranchesView from './BranchesView.svelte'
  import ChangesView from './ChangesView.svelte'
  import HistoryView from './HistoryView.svelte'
  import LiveHandOff from './LiveHandOff.svelte'
  import Menu, { type MenuItem } from './Menu.svelte'
  import OlderVersionNotice from './OlderVersionNotice.svelte'
  import AboutDialog from './AboutDialog.svelte'
  import BisectBar from './BisectBar.svelte'
  import BisectDialog from './BisectDialog.svelte'
  import ExportDialog from './ExportDialog.svelte'
  import ListsDialog from './ListsDialog.svelte'
  import NotionDialog from './NotionDialog.svelte'
  import ProjectCheck from './ProjectCheck.svelte'
  import TaskList from './TaskList.svelte'
  import { app, TAB_ORDER } from './state.svelte'
  import { bisecting } from './bisect.svelte'
  import { bridge } from './bridge'
  import { api } from './api'
  import { withSomethingNew } from './incoming'
  import { onArrows } from './arrows'
  import { tick, untrack } from 'svelte'

  let { onchange }: { onchange?: () => void } = $props()

  type Tab = typeof app.tab
  // The tabs in your order (drag one, or Alt+←/→): Changes, Tasks, Branches, History at first.
  let TABS = $derived(app.tabOrder)
  const NAMES: Record<Tab, string> = { tasks: 'Tasks', changes: 'Changes', history: 'History', branches: 'Branches' }
  let dragging = $state<Tab | ''>('') // the tab being dragged
  let landing = $state(-1) // where it would land: before tab i (TABS.length: at the end)
  let moved = $state('') // said to a screen reader after a move

  async function moveTo(t: Tab, i: number) {
    await app.moveTab(t, i)
    const at = app.tabOrder.indexOf(t)
    moved = `${NAMES[t]} moved to ${at + 1} of ${app.tabOrder.length}`
    await tick()
    document.getElementById(`tab-${t}`)?.focus()
  }

  function tabKeys(e: KeyboardEvent, t: Tab) {
    if (e.altKey && (e.key === 'ArrowLeft' || e.key === 'ArrowRight')) {
      e.preventDefault()
      const i = TABS.indexOf(t)
      void moveTo(t, e.key === 'ArrowLeft' ? i - 1 : i + 1)
      return
    }
    onArrows(e, [...tablist.querySelectorAll<HTMLElement>('[role=tab]')], i => (app.tab = TABS[i]))
  }

  function over(e: DragEvent, i: number) {
    if (!dragging) return
    e.preventDefault()
    const box = (e.currentTarget as HTMLElement).getBoundingClientRect()
    landing = !Number.isFinite(e.clientX) || e.clientX < box.left + box.width / 2 ? i : i + 1 // (its left half: before it)
  }

  function dropped(e: DragEvent) {
    e.preventDefault()
    const t = dragging
    const at = landing
    dragging = ''
    landing = -1
    if (!t || at < 0) return
    const from = TABS.indexOf(t)
    void moveTo(t, at > from ? at - 1 : at)
  }
  let tablist: HTMLElement
  const askedTab = new URLSearchParams(location.search).get('tab') as Tab | null
  // (a song with no versions yet: every file is new, and the count says nothing)
  let changes = $derived(app.status?.version ? app.status.changes.length : 0)
  let openTasks = $derived(app.tasks.filter(t => !t.done).length)
  // Reading a big song's files can take minutes: after a couple of seconds,
  // how far it's got ("1.2 GB of 2.4 GB read").
  let reading = $derived(app.progress && app.progress.total > 0 && app.progress.seconds >= 2
    ? `${bytes(app.progress.done)} of ${bytes(app.progress.total)} read` : null)
  let checking = $state(false)
  let exporting = $state(false)
  let bisectAsk = $state(false)
  let bisectingNow = $derived(bisecting.active)
  // A Find when it broke the engine kept: this window may have just started
  // with the set, at the version being checked.
  $effect(() => {
    const p = app.project
    // (only when the song changes: resume reads the search, and Back to
    // latest clearing it mustn't start a resume that brings it back)
    if (p) untrack(() => void bisecting.resume(p))
  })
  let about = $state(false)
  let notioning = $state(false)
  let listing = $state<'' | 'milestones' | 'stages'>('')

  // The tab it opens on: the first one (Changes, where you save, unless you
  // moved another first).
  let decided = ''
  $effect(() => {
    const p = app.project
    if (!p || !app.status || decided === p) return
    decided = p
    app.tab = askedTab && TABS.includes(askedTab) ? askedTab : TABS[0]
  })

  // Opened tabs stay, and each keeps its own scroll position: the window
  // (the app's main, or the plugin's) scrolls, so it's read as a tab is
  // left and put back as it's shown again. A link that opens a version
  // starts at the top, where the version shows.
  let opened = $state<Set<Tab>>(new Set())
  let kept: { project: string; tab: Tab | ''; top: Partial<Record<Tab, number>> } = { project: '', tab: '', top: {} }
  const scroller = () => tablist?.closest<HTMLElement>('main') ?? null
  $effect.pre(() => {
    const t = app.tab
    const p = app.project
    untrack(() => {
      if (kept.project !== p) {
        kept = { project: p, tab: '', top: {} }
        opened = new Set()
      }
      const el = scroller()
      if (kept.tab && kept.tab !== t && el) kept.top[kept.tab] = el.scrollTop
      if (app.showVersion) kept.top[t] = 0
      if (!opened.has(t)) opened = new Set([...opened, t])
    })
  })
  $effect(() => {
    const t = app.tab
    untrack(() => {
      if (kept.tab === t) return
      kept.tab = t
      const el = scroller()
      if (el) el.scrollTop = kept.top[t] ?? 0
      if (app.jumped) {
        app.jumped = false
        void tick().then(() => document.getElementById(`panel-${t}`)?.focus({ preventScroll: true }))
      }
    })
  })

  // Branches with something new to bring in: the only count Branches shows.
  let incoming = $derived.by(() => {
    const has = withSomethingNew(app.branches, app.allVersions.length ? app.allVersions : app.versions)
    return app.branches.filter(has).length
  })
  let linked = $derived(!!app.notion?.link)
  let notionTrouble = $derived(!!app.notion?.link?.last_error || (linked && !app.notion?.connection.connected))
  // Grouped by what they're for, so a glance finds the one you want.
  let menu = $derived<MenuItem[]>([
    ...(onchange ? [{ label: 'Change song…', group: 'Song', run: onchange, hint: 'Pick another song’s project folder for this plugin' }] : []),
    { label: 'Song check', group: 'Song', run: () => (checking = true), hint: 'The sets, the Live that saved them, their plugins, and where the samples are' },
    ...(app.versions.length > 2 ? [{ label: 'Find when it broke…', group: 'Song', run: () => (bisectAsk = true),
      hint: 'Something sounds wrong now that was right before: find the version that changed it' }] : []),
    { label: 'Export…', group: 'Song', run: () => (exporting = true), hint: 'Save the song’s versions, notes and tasks as a file, for a spreadsheet or another app' },
    { label: 'Refresh', group: 'Song', run: () => void app.refresh(), hint: 'Read the project again' },
    { label: 'Milestones…', group: 'More', run: () => (listing = 'milestones'), hint: 'The tags offered for versions: add, rename, colour' },
    { label: 'Stages…', group: 'More', run: () => (listing = 'stages'), hint: 'The stages offered for tasks: add, rename, colour' },
    { label: !linked ? 'Notion…' : notionTrouble ? 'Notion: needs a look' : 'Notion ✓', group: 'More', run: () => (notioning = true),
      hint: 'Link this song to its page in Notion (optional)' },
    { label: 'Dark', group: 'Window', checked: app.appearance === 'dark', run: () => void app.setAppearance('dark') },
    { label: 'Light', group: 'Window', checked: app.appearance === 'light', run: () => void app.setAppearance('light') },
    { label: 'Match my computer', group: 'Window', checked: app.appearance === 'system', run: () => void app.setAppearance('system') },
    { label: 'Reset tab order', group: 'Window', run: () => void app.setTabOrder([...TAB_ORDER]),
      hint: 'Changes, Tasks, Branches, History' },
    { label: 'About and help…', group: 'Help', run: () => (about = true), hint: 'The version, the user guide, a problem report for a bug report' },
  ])
</script>

<header class="top">
  <div class="who">
    <h1>{app.current?.name ?? app.status?.project ?? ''}</h1>
    <div class="faint small sub">
      <span>on <span class="branch">{app.branch}</span></span>
      {#if app.latestMilestone}
        <span class="latest" use:help={'The latest milestone on the way to where you are'}
          style:--c={app.colorOf('milestones', app.latestMilestone.name) || null}>⚑ {app.latestMilestone.name}, {ago(app.latestMilestone.time, app.now)}</span>
      {/if}
      {#if app.liveBlocks}
        <span class="pill live" use:help={(bridge.present
          ? 'Switching, going back or merging closes the set in Live for a moment and opens it again: you’ll be asked first.'
          : 'Save and close the set in Live before switching, going back or merging: Live would save over the files.')}>
          <span class="dot" aria-hidden="true"></span>{app.liveBlocks === '?' ? 'Live is open' : 'Open in Live'}</span>
      {/if}
      {#if linked}
        <button class="pill notion" class:trouble={notionTrouble} onclick={() => (notioning = true)}
          title={notionTrouble ? 'Notion needs a look' : 'Linked to Notion'}>
          <span class="dot" aria-hidden="true"></span>Notion{notionTrouble ? ': needs a look' : ''}</button>
      {/if}
      {#if app.loading && !app.working}<span>{reading ?? 'reading…'}</span>{/if}
      {#if app.working && !app.asking}<span class="working"><span class="spin" aria-hidden="true"></span>{app.working}…{#if reading}
        <span class="reading">{reading}</span>{/if}</span>{/if}
    </div>
  </div>
  <Menu label="More" items={menu} />
</header>

{#if app.error?.code === 'unreachable'}
  <div class="banner error" role="alert">
    {app.reviving ? 'Starting DAW Commit again…' : app.error.message}
  </div>
{:else if app.error}
  <div class="banner error" role="alert">{app.error.message}</div>
{/if}
<LiveHandOff />
<BackupProgress />
{#if app.update?.newer && !app.updateDismissed}
  <div class="banner info update" role="status">
    <span>DAW Commit {app.update.latest} is out.</span>
    <button class="ghost tiny" onclick={() => void api.openLink('release').catch(() => {})}>See what’s new</button>
    <button class="ghost tiny" aria-label="Hide this note" onclick={() => (app.updateDismissed = true)}>✕</button>
  </div>
{/if}
{#if app.status?.recovered}
  <div class="banner info">A switch that stopped half-way was put back. Nothing was lost.</div>
{/if}

<BisectBar />
{#if app.status?.on_older_version && !bisectingNow}
  <div class="older-slot"><OlderVersionNotice /></div>
{/if}

<!-- Tabs (WAI-ARIA's pattern): Tab reaches the chosen one; arrow keys,
     Home and End move between them. -->
<div class="tabs" role="tablist" aria-label="Project" bind:this={tablist}>
  {#each TABS as t, i (t)}
    {@const n = t === 'tasks' ? openTasks : t === 'changes' ? changes : t === 'branches' ? incoming : 0}
    <button role="tab" id="tab-{t}" aria-controls="panel-{t}" aria-selected={app.tab === t} tabindex={app.tab === t ? 0 : -1}
      class:on={app.tab === t} class:dragging={dragging === t} class:land-before={landing === i && dragging !== t}
      class:land-after={landing === TABS.length && i === TABS.length - 1 && dragging !== t}
      draggable="true" use:help={'Drag to move it (Alt+←/→)'}
      ondragstart={e => { dragging = t; e.dataTransfer?.setData('text/plain', t) }} ondragend={() => { dragging = ''; landing = -1 }}
      ondragover={e => over(e, i)} ondrop={dropped} onclick={() => (app.tab = t)} onkeydown={e => tabKeys(e, t)}>
      {NAMES[t]}{#if n}<span class="count">{n}<span class="sr-only">{t === 'tasks' ? ' to do' : t === 'changes' ? ' changed' : ' with something new'}</span></span>{/if}
    </button>
  {/each}
</div>

<p class="sr-only" aria-live="polite">{moved}</p>

{#key app.project}
  {#each TABS as t (t)}
    {#if opened.has(t) || app.tab === t}
      <div class="content" role="tabpanel" id="panel-{t}" aria-labelledby="tab-{t}" tabindex="-1" hidden={app.tab !== t}>
        {#if t === 'tasks'}
          <TaskList tasks={app.tasks} />
        {:else if t === 'changes'}
          <ChangesView />
        {:else if t === 'branches'}
          <BranchesView />
        {:else}
          <HistoryView />
        {/if}
      </div>
    {/if}
  {/each}
{/key}

{#if notioning}
  <NotionDialog onclose={() => (notioning = false)} />
{/if}
{#if about}
  <AboutDialog onclose={() => (about = false)} />
{/if}
{#if exporting}
  <ExportDialog onclose={() => (exporting = false)} />
{/if}
{#if bisectAsk}
  <BisectDialog onclose={() => (bisectAsk = false)} />
{/if}
{#if listing}
  <ListsDialog kind={listing} onclose={() => (listing = '')} />
{/if}
{#if checking}
  <ProjectCheck onclose={() => (checking = false)} />
{/if}

<style>
  /* A tab a link opened gets focus; the outline only shows from the keyboard. */
  .update {
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .update span {
    flex: 1;
  }

  /* (focused only by the window, to move a screen reader there: no ring
     around the whole tab) */
  .content:focus {
    outline: none;
  }

  .top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 12px;
  }

  .who {
    min-width: 0;
  }

  .sub {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 4px 10px;
  }

  .pill {
    display: inline-flex;
    align-items: center;
    gap: 5px;
    padding: 1px 8px;
    border-radius: 999px;
    font-size: var(--fs-xs);
    border: 1px solid var(--line);
    background: transparent;
    color: var(--muted);
    line-height: 1.6;
  }

  .pill .dot {
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--ok);
  }

  .pill.live .dot {
    background: var(--warn);
  }

  .pill.notion.trouble {
    color: var(--warn);
    border-color: var(--warn-line);
  }

  .pill.notion.trouble .dot {
    background: var(--warn);
  }

  .working {
    display: inline-flex;
    align-items: center;
    gap: 6px;
    color: var(--accent-text);
  }

  .reading {
    color: var(--muted);
    font-variant-numeric: tabular-nums;
  }

  .spin {
    width: 10px;
    height: 10px;
    border-radius: 50%;
    border: 2px solid var(--accent-line);
    border-top-color: var(--accent);
    animation: spin 0.8s linear infinite;
  }

  @keyframes spin {
    to {
      transform: rotate(360deg);
    }
  }

  @media (prefers-reduced-motion: reduce) {
    .spin {
      animation: none;
    }
  }

  h1 {
    margin: 0;
    font-size: var(--fs-xl);
  }

  .small {
    font-size: var(--fs-sm);
  }

  .older-slot {
    margin-bottom: 12px;
  }


  .latest {
    padding: 0 6px;
    border-radius: 8px;
    background: color-mix(in srgb, var(--c, var(--accent)) 16%, transparent);
    border: 1px solid var(--c, var(--accent-line));
    color: var(--text);
    white-space: nowrap;
  }

  .branch {
    color: var(--accent-text);
    font-weight: 600;
  }

  .tabs {
    display: flex;
    gap: 4px;
    overflow-x: auto;
    scrollbar-width: none;
    border-bottom: 1px solid var(--line);
    margin-bottom: 14px;
  }

  .tabs button {
    border: none;
    border-bottom: 2px solid transparent;
    border-radius: 0;
    background: transparent;
    color: var(--muted);
    padding: 7px 12px;
  }

  .tabs button.dragging {
    opacity: .5;
  }

  .tabs button.land-before {
    box-shadow: inset 2px 0 0 var(--accent);
  }

  .tabs button.land-after {
    box-shadow: inset -2px 0 0 var(--accent);
  }

  .tabs button.on {
    color: var(--text);
    border-bottom-color: var(--accent);
  }

  .count {
    margin-left: 4px;
    padding: 0 6px;
    border-radius: 8px;
    font-size: var(--fs-xs);
    background: var(--accent);
    color: var(--accent-ink);
  }


  .banner {
    padding: 9px 12px;
    border-radius: var(--r);
    margin-bottom: 12px;
  }

  .banner.error {
    background: var(--danger-bg);
    border: 1px solid var(--danger-line);
  }

  .banner.info {
    background: var(--info-bg);
    border: 1px solid var(--info-line);
  }
</style>
