<script lang="ts">
  import { help } from './hint.svelte'
  import BackupDialog from './BackupDialog.svelte'
  import BranchKind from './BranchKind.svelte'
  import MergeDialog from './MergeDialog.svelte'
  import Menu from './Menu.svelte'
  import { api } from './api'
  import { clashWith, fullName, groups, type Kind } from './branchkinds'
  import { branchColors } from './graph'
  import { ago, title } from './format'
  import { AppState, app } from './state.svelte'
  import type { Branch } from './types'

  let name = $state('')
  let kind = $state<Kind>('idea')
  let milestone = $state('')
  let whole = $derived(fullName(kind, milestone, name))
  let clash = $derived(clashWith(whole, app.branches))
  let folded = $state<Record<string, boolean>>({})
  let byKind = $derived(groups(app.branches, app.milestones))
  let older = $derived(app.status?.on_older_version ?? false)
  const needLatest = 'You’re on an older version: go back to the latest, or start a branch from here, first'
  let merging = $state('')
  let backingUp = $state<Branch | null>(null)

  async function create(e: Event) {
    e.preventDefault()
    const n = whole
    if (!n) return
    await app.act('Starting a branch', () => api.newBranch(app.project, n),
      () => (app.status?.changes.length ? `You're on ${n} now: your changes came along` : `You're on ${n} now`))
    name = ''
  }

  async function switchTo(b: string) {
    await app.act(`Switching to ${b}`, () => api.switchTo(app.project, b), m => AppState.moveNote(m),
      { action: 'switch', body: { branch: b } })
  }

  async function archive(b: string) {
    if (!(await app.confirm({ title: `Put ${b} away?`, yes: 'Put it away',
      text: 'It’s taken off the list of branches. Its versions are kept.' }))) return
    await app.act('Archiving', () => api.archiveBranch(app.project, b), () => `Archived ${b}`)
  }

  // What the branch you're on already has: a branch whose latest version
  // is in it has nothing new to merge.
  let have = $derived.by(() => {
    const all = new Map((app.allVersions.length ? app.allVersions : app.versions).map(v => [v.id, v]))
    const seen = new Set<string>()
    const todo = [app.branches.find(b => b.current)?.head ?? '']
    while (todo.length) {
      const id = todo.pop()!
      if (!id || seen.has(id)) continue
      seen.add(id)
      todo.push(...(all.get(id)?.parents ?? []))
    }
    return { seen, known: all.size > 0 }
  })
  const somethingToMerge = (b: Branch) => !!b.head && !b.current && (!have.known || !have.seen.has(b.head))

  // The same color as the branch's lane in History.
  let laneOf = $derived(branchColors(app.allVersions.length ? app.allVersions : app.versions))
  const colour = (name: string) => `var(--lane-${laneOf(name)})`
</script>

<section class="branches">
  {#if !older}
  <form class="new" onsubmit={create}>
    <BranchKind bind:kind bind:milestone {name} />
    <input placeholder="New branch, e.g. “louder chorus”" bind:value={name} aria-label="New branch name" />
    <button class="primary" type="submit" disabled={!name.trim() || !!clash || !!app.working}>Start branch</button>
  </form>
  {#if clash}<p class="small warn will" role="status">{clash}</p>
  {:else if whole && whole !== name.trim()}<p class="faint small will">It will be called “{whole}”.</p>{/if}
  <p class="muted small" use:help={"It starts from the version you're on and takes your changes with it. Switching back parks what you haven't saved until you return."}>
    A place to try an idea.</p>
  {/if}

  {#each byKind as g (g.kind)}
    {#if g.kind}
      <h2 class="kind">
        <button class="fold" aria-expanded={!folded[g.kind]} onclick={() => (folded = { ...folded, [g.kind]: !folded[g.kind] })}>
          <span aria-hidden="true">{folded[g.kind] ? '▸' : '▾'}</span> {g.label}
          <span class="faint small">{g.branches.length} branch{g.branches.length === 1 ? '' : 'es'}</span>
        </button>
      </h2>
    {/if}
    {#if !folded[g.kind]}
  <ul class="list" aria-label={g.kind ? g.label : 'Branches'}>
    {#each g.branches as b (b.key)}
      <li class:current={b.current}>
        <span class="swatch" style:background={colour(b.name)}></span>
        <div class="info">
          <div class="name">{b.name} {#if b.current}<span class="tag">current</span>{/if}</div>
          <div class="faint small">
            {#if b.latest}{title(b.latest.message)} · {ago(b.latest.time, app.now)}
              <button class="link" aria-label="See its versions on {b.name} (opens History)" onclick={() => app.openVersion(b.latest!.id)}>See its versions</button>
            {:else}no versions yet{/if}
          </div>
        </div>
        <div class="actions">
          {#if !b.current}
            {#if somethingToMerge(b)}
              <button onclick={() => (merging = b.name)} disabled={!!app.working || older}
                title={older ? needLatest : `Bring what's new on ${b.name} into ${app.branch}`}>Merge into {app.branch}</button>
            {/if}
            <button class="primary-outline" onclick={() => switchTo(b.name)} disabled={!!app.working || !b.head || older}
              title={older ? needLatest : undefined}>Switch</button>
          {/if}
          <Menu label="More for {b.name}" items={[
            { label: 'Back up…', run: () => (backingUp = b), disabled: !!app.working || !b.head,
              hint: 'Save this branch’s latest version as a Live Set you can open any time' },
            ...(!b.current && !somethingToMerge(b) && b.head ? [{ label: `Merge into ${app.branch}`, run: () => (merging = b.name),
              disabled: !!app.working || older, hint: 'Nothing new to merge right now' }] : []),
            ...(!b.current && b.name !== 'main' ? [{ label: `Put ${b.name} away`, run: () => void archive(b.name), danger: true,
              hint: 'Take it off the list. Its versions are kept.' }] : []),
          ]} />
        </div>
      </li>
    {/each}
  </ul>
    {/if}
  {/each}
</section>

{#if backingUp}
  <BackupDialog ref={backingUp.name} id={backingUp.head} message={backingUp.latest?.message ?? ''} branch={backingUp.name}
    onclose={() => (backingUp = null)} />
{/if}

{#if merging}
  <MergeDialog branch={merging} onclose={() => (merging = '')} />
{/if}

<style>
  .link {
    border: none;
    background: none;
    padding: 0;
    margin-left: 6px;
    color: var(--accent-text);
    text-decoration: underline;
    text-underline-offset: 2px;
    font-size: inherit;
  }

  .branches {
    display: grid;
    grid-template-columns: minmax(0, 1fr); /* (not wider than the window: long lines wrap or cut) */
    gap: 10px;
    align-content: start;
  }

  .new {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }

  .will {
    margin: -4px 0 0;
  }

  h2.kind {
    margin: 6px 0 0;
    font-size: inherit;
  }

  .fold {
    border: 0;
    background: none;
    padding: 2px 0;
    font-weight: 600;
    color: inherit;
    display: flex;
    gap: 6px;
    align-items: baseline;
  }

  .new input {
    flex: 1;
  }

  .small {
    font-size: var(--fs-sm);
    margin: 0;
  }

  .list {
    list-style: none;
    margin: 0;
    padding: 6px;
    background: var(--panel);
    border: 1px solid var(--line);
    border-radius: var(--r-lg);
  }

  li {
    display: flex;
    align-items: center;
    gap: 12px;
    padding: 9px 8px;
    border-radius: var(--r);
  }

  li + li {
    border-top: 1px solid var(--line-soft);
  }

  li.current {
    background: var(--accent-soft);
  }

  .swatch {
    width: 10px;
    height: 28px;
    border-radius: 4px;
    flex: none;
  }

  .info {
    flex: 1;
    min-width: 0;
  }

  .name {
    font-weight: 600;
  }

  .tag {
    font-weight: 400;
    font-size: var(--fs-xs);
    padding: 1px 7px;
    border-radius: 8px;
    background: var(--accent);
    color: var(--accent-ink);
    margin-left: 6px;
  }

  .actions {
    display: flex;
    gap: 6px;
    align-items: center;
    flex-wrap: wrap;
    justify-content: flex-end;
  }

  .primary-outline {
    border-color: var(--accent-line);
    color: var(--accent-text);
  }
</style>
