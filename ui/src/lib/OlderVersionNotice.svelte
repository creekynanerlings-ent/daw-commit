<script lang="ts">
  // On an older version of a branch: saving a version, merging, switching and
  // undoing need the branch's latest version (a new version goes on top of
  // it), so say so where those buttons are, with the ways on: back to the
  // latest, this version as the latest again (a new version on top, nothing
  // lost), or a new branch that starts here.
  import { help } from './hint.svelte'
  import BranchKind from './BranchKind.svelte'
  import Menu from './Menu.svelte'
  import { api } from './api'
  import { clashWith, fullName, slashIn, type Kind } from './branchkinds'
  import { short, title } from './format'
  import { app } from './state.svelte'

  let { what = 'Saving a version, merging, switching branches and undo' }: { what?: string } = $props()

  let name = $state('')
  let kind = $state<Kind>('idea')
  let milestone = $state('')
  let custom = $state('')
  let clash = $derived(slashIn(name, custom) || clashWith(fullName(kind, milestone, name, custom), app.branches))
  let keeping = $state(false) // the description box for Keep this one
  let branching = $state(false) // the form for Start a branch from here
  let keepMessage = $state('')
  let here = $derived(app.allVersions.find(v => v.id === app.status?.version) ?? app.versions.find(v => v.id === app.status?.version))

  function back() {
    app.act('Going back', () => api.goto(app.project, 'latest'), () => 'Back on the latest version',
      { action: 'goto', body: { ref: 'latest' } })
  }

  function askKeep() {
    keepMessage = `Back to “${here ? title(here.message) : short(app.status?.version ?? '')}”`
    branching = false
    keeping = true
  }

  async function keep(e: Event) {
    e.preventDefault()
    const m = keepMessage.trim()
    if (!m) return
    // (it saves the files as they are: Live can keep the song open)
    const r = await app.act('Keeping this one', () => api.keep(app.project, m),
      r => r.saved ? 'Saved: this version is the latest again, and the newer ones are still in History'
        : 'It is the same as the latest version: you are on the latest')
    if (r) keeping = false
  }

  async function branchHere(e: Event) {
    e.preventDefault()
    const n = fullName(kind, milestone, name, custom)
    if (!n) return
    await app.act('Starting a branch', () => api.newBranch(app.project, n),
      () => `You're on ${n} now, starting from this version: you can save and bring it in later`)
    name = ''
    branching = false
  }
</script>

<!-- One slim line, like Live's own notices: where you are, the way back,
     and the other two choices in its ⋯ (each opens its own small form). -->
<div class="older">
  <p class="line" role="status" use:help={`An older version of ${app.branch}. ${what} need the latest, because a new version goes on top of it.`}>
    <span class="dot" aria-hidden="true"></span>
    <span class="where">Listening to {#if here}“{title(here.message)}”{:else}an older version{/if}</span>
  </p>
  <button class="primary" onclick={back} disabled={!!app.working}>Back to latest</button>
  <Menu label="Other choices for this version" items={[
    { label: 'Keep this one…', run: askKeep, disabled: !!app.working,
      hint: 'Save this version (with any changes) as the newest, on top of the latest. Nothing is lost.' },
    { label: 'Start a branch from here…', run: () => { keeping = false; branching = true }, disabled: !!app.working,
      hint: 'Try an idea from this version on its own branch' },
  ]} />
</div>
{#if branching}
  <form class="more" onsubmit={branchHere}>
    <BranchKind bind:kind bind:milestone bind:custom />
    <!-- svelte-ignore a11y_autofocus -->
    <input placeholder="New branch name" bind:value={name} aria-label="Branch to start from this version" autofocus
      autocapitalize="off" autocorrect="off" spellcheck="false" />
    <button type="button" class="ghost" onclick={() => (branching = false)}>Cancel</button>
    <button type="submit" class="primary" disabled={!name.trim() || !!clash || !!app.working}>Start branch</button>
    {#if clash}<p class="small warn" role="status">{clash}</p>{/if}
  </form>
{/if}
{#if keeping}
  <form class="more" onsubmit={keep}>
    <!-- svelte-ignore a11y_autofocus -->
    <input bind:value={keepMessage} aria-label="Describe the new version" autofocus
      use:help={'It goes on top of the latest; the newer versions stay in History.'} />
    <button type="button" class="ghost" onclick={() => (keeping = false)}>Cancel</button>
    <button type="submit" class="primary" disabled={!keepMessage.trim() || !!app.working}>Keep this one</button>
  </form>
{/if}

<style>
  .older {
    display: flex;
    align-items: center;
    gap: 10px;
    padding: 6px 8px 6px 12px;
    border-radius: var(--r);
    background: var(--warn-bg);
    border: 1px solid var(--warn-line);
  }

  .line {
    flex: 1;
    min-width: 0;
    margin: 0;
    display: flex;
    align-items: center;
    gap: 8px;
  }

  .where {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .dot {
    flex: none;
    width: 8px;
    height: 8px;
    border-radius: 50%;
    background: var(--warn);
  }

  .more {
    display: flex;
    flex-wrap: wrap;
    align-items: center;
    gap: 6px;
    margin-top: 6px;
  }

  .more input {
    flex: 1;
    min-width: 160px;
  }

  .more .warn {
    flex-basis: 100%;
    margin: 0;
  }
</style>
