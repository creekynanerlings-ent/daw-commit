<script lang="ts">
  // One project: its header, what Live has open, and the Changes, History
  // and Branches tabs. The app shows it beside the project list; the plugin
  // shows it alone.
  import BackupProgress from './BackupProgress.svelte'
  import BranchesView from './BranchesView.svelte'
  import ChangesView from './ChangesView.svelte'
  import HistoryView from './HistoryView.svelte'
  import LiveHandOff from './LiveHandOff.svelte'
  import OlderVersionNotice from './OlderVersionNotice.svelte'
  import ExportDialog from './ExportDialog.svelte'
  import NotionDialog from './NotionDialog.svelte'
  import ProjectCheck from './ProjectCheck.svelte'
  import { short } from './format'
  import { app } from './state.svelte'
  import { bridge } from './bridge'
  import { onArrows } from './arrows'

  let { onchange }: { onchange?: () => void } = $props()

  type Tab = 'changes' | 'history' | 'branches'
  const TABS: Tab[] = ['changes', 'history', 'branches']
  let tablist: HTMLElement
  const askedTab = new URLSearchParams(location.search).get('tab')
  let tab = $state<Tab>(askedTab === 'history' || askedTab === 'branches' ? askedTab : 'changes')
  let changes = $derived(app.status?.changes.length ?? 0)
  let checking = $state(false)
  let exporting = $state(false)
  let notioning = $state(false)
</script>

<header class="top">
  <div>
    <h1>{app.current?.name ?? app.status?.project ?? ''}</h1>
    <div class="faint small">
      on <span class="branch">{app.branch}</span>
      {#if app.status?.version} · version {short(app.status.version)}{/if}
      {#if app.status?.on_older_version}<span class="past-tag">older version</span>{/if}
      {#if app.loading} · reading…{/if}
      {#if app.working && !app.asking} · {app.working}…{/if}
    </div>
  </div>
  <div class="actions">
    {#if onchange}<button class="ghost" onclick={onchange}>Change project…</button>{/if}
    <button class="ghost" onclick={() => (checking = true)}
      title="The sets, the Live that saved them, their plugins, and where the samples are">Project check</button>
    <button class="ghost" onclick={() => (exporting = true)}
      title="Save the song's versions, notes and tasks as a file, for a spreadsheet or another app">Export…</button>
    <button class="ghost" onclick={() => (notioning = true)}
      title="Link this song to its page in Notion (optional)">{app.notion?.link ? 'Notion ✓' : 'Notion…'}</button>
    <button class="ghost" onclick={() => app.refresh()} title="Read the project again">↻ Refresh</button>
  </div>
</header>

{#if app.error?.code === 'unreachable'}
  <div class="banner error">
    {app.reviving ? 'Starting DAW Commit again…' : app.error.message}
  </div>
{:else if app.error}
  <div class="banner error">{app.error.message}</div>
{/if}
<LiveHandOff />
<BackupProgress />
{#if app.liveBlocks}
  <div class="banner live">
    {app.liveBlocks === '?'
      ? 'Ableton Live is running. Save and close the set before switching, going back or merging: Live would save over the files.'
      : bridge.present
        ? `${app.liveBlocks.replace(/\.als$/i, '')} is open in Live: switching, going back or merging closes it for a moment and opens it again.`
        : `${app.liveBlocks} is open in Live. Save and close it before switching, going back or merging.`}
  </div>
{/if}
{#if app.status?.recovered}
  <div class="banner info">A switch that stopped half-way was put back: your files are as version {short(app.status.recovered.version)}.</div>
{/if}

{#if app.status?.on_older_version}
  <div class="older-slot"><OlderVersionNotice /></div>
{/if}

<!-- Tabs (WAI-ARIA's pattern): Tab reaches the chosen one; arrow keys,
     Home and End move between them. -->
<div class="tabs" role="tablist" aria-label="Project" bind:this={tablist}>
  {#each TABS as t (t)}
    <button role="tab" id="tab-{t}" aria-controls="panel-{t}" aria-selected={tab === t} tabindex={tab === t ? 0 : -1}
      class:on={tab === t} onclick={() => (tab = t)}
      onkeydown={e => onArrows(e, [...tablist.querySelectorAll<HTMLElement>('[role=tab]')], i => (tab = TABS[i]))}>
      {#if t === 'changes'}Changes {#if changes}<span class="count">{changes}</span>{/if}
      {:else if t === 'history'}History
      {:else}Branches <span class="count soft">{app.branches.length}</span>{/if}
    </button>
  {/each}
</div>

<div class="content" role="tabpanel" id="panel-{tab}" aria-labelledby="tab-{tab}">
  {#if tab === 'changes'}
    <ChangesView />
  {:else if tab === 'history'}
    <HistoryView />
  {:else}
    <BranchesView />
  {/if}
</div>

{#if notioning}
  <NotionDialog onclose={() => (notioning = false)} />
{/if}
{#if exporting}
  <ExportDialog onclose={() => (exporting = false)} />
{/if}
{#if checking}
  <ProjectCheck onclose={() => (checking = false)} />
{/if}

<style>
  .top {
    display: flex;
    justify-content: space-between;
    align-items: flex-start;
    margin-bottom: 12px;
  }

  .actions {
    display: flex;
    gap: 4px;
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

  .past-tag {
    margin-left: 6px;
    padding: 1px 7px;
    border-radius: 8px;
    font-size: var(--fs-xs);
    color: var(--warn);
    background: var(--warn-bg);
    border: 1px solid var(--warn-line);
  }

  .branch {
    color: var(--accent-text);
    font-weight: 600;
  }

  .tabs {
    display: flex;
    gap: 4px;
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

  .count.soft {
    background: var(--panel-3);
    color: var(--muted);
  }

  .banner {
    padding: 9px 12px;
    border-radius: var(--r);
    margin-bottom: 12px;
  }

  .banner.live {
    background: var(--warn-bg);
    border: 1px solid var(--warn-line);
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
