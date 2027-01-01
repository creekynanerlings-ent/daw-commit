<script lang="ts">
  // The projects the app knows: pick one, or add a project folder.
  import { help } from './hint.svelte'
  import { ApiError, api } from './api'
  import { ago } from './format'
  import { app } from './state.svelte'
  import type { Project } from './types'

  // Recent first; by name; or the oldest activity first (ideas left lying).
  type Order = 'recent' | 'name' | 'oldest'
  function storedOrder(): Order {
    try {
      const o = localStorage.getItem('dcm.projectOrder')
      return o === 'name' || o === 'oldest' ? o : 'recent'
    } catch {
      return 'recent'
    }
  }
  let order = $state<Order>(storedOrder())
  $effect(() => {
    try {
      localStorage.setItem('dcm.projectOrder', order)
    } catch {
      // (no storage: the order only lasts this time)
    }
  })
  const lastTime = (p: Project) => (p.last ? new Date(p.last.time).getTime() : 0)
  let sorted = $derived([...app.projects].sort((a, b) =>
    order === 'name' ? a.name.localeCompare(b.name)
      : order === 'recent' ? lastTime(b) - lastTime(a) || a.name.localeCompare(b.name)
        : (lastTime(a) || Infinity) - (lastTime(b) || Infinity) || a.name.localeCompare(b.name)))
  /** "main · 3 days ago · Mix" */
  function where(p: Project): string {
    return [p.branch, p.last && ago(p.last.time, app.now), p.tag].filter(Boolean).join(' · ')
  }

  let adding = $state(false)
  let path = $state('')
  let init = $state(true)
  let error = $state('')

  async function add(e: Event) {
    e.preventDefault()
    error = ''
    try {
      app.projects = await api.addProject(path.trim(), init)
      const added = app.projects[app.projects.length - 1]
      adding = false
      path = ''
      if (added) await app.open(added.path)
    } catch (err) {
      error = (err as ApiError).message
    }
  }

  async function remove(p: string) {
    const name = app.projects.find(x => x.path === p)?.name ?? p
    if (!(await app.confirm({ title: `Take ${name} off the list?`, yes: 'Take it off',
      text: 'Its folder and its versions stay as they are. You can add it again any time.' }))) return
    app.projects = await api.removeProject(p)
    if (app.project === p) await app.open(app.projects.find(x => !x.missing)?.path ?? '')
  }
</script>

<nav class="side">
  <div class="brand">
    <span class="logo" aria-hidden="true"></span>
    <span>DAW Commit</span>
  </div>
  <div class="label faint">
    <span>Projects</span>
    {#if app.projects.length > 1}
      <select class="order" aria-label="Order of the projects" bind:value={order}>
        <option value="recent">Recent first</option>
        <option value="name">By name</option>
        <option value="oldest">Oldest activity first</option>
      </select>
    {/if}
  </div>
  <ul>
    {#each sorted as p (p.path)}
      <li>
        <button class="project" class:active={p.path === app.project} disabled={p.missing}
          title={p.missing ? `${p.path} isn't there any more` : p.last ? `${p.path}\nLast version: ${p.last.message}` : p.path}
          onclick={() => app.open(p.path)}>
          <span class="pname">
            {p.name}{#if p.missing}<span class="faint"> (gone)</span>{/if}
            {#if p.changes}<span class="dot" use:help={'Changes not saved as a version yet'}><span class="sr-only">, changes not saved as a version</span></span>{/if}
          </span>
          {#if where(p)}<span class="where faint">{where(p)}{#if p.todos}{' · '}☐ {p.todos}<span class="sr-only"> open tasks</span>{/if}</span>{/if}
        </button>
        <button class="ghost x" aria-label="Take {p.name} off the list" onclick={() => remove(p.path)}>×</button>
      </li>
    {/each}
  </ul>
  {#if adding}
    <form class="add" onsubmit={add}>
      <input bind:value={path} placeholder="/Users/you/Music/My Song Project" aria-label="Project folder" />
      <label class="faint small"><input type="checkbox" bind:checked={init} /> Turn on versions</label>
      {#if error}<div class="error small" role="alert">{error}</div>{/if}
      <div class="row">
        <button type="button" onclick={() => ((adding = false), (error = ''))}>Cancel</button>
        <button class="primary" type="submit" disabled={!path.trim()}>Add</button>
      </div>
    </form>
  {:else}
    <button class="addbtn" onclick={() => (adding = true)}>+ Add project</button>
  {/if}
</nav>

<style>
  .side {
    background: var(--bg-sunken);
    border-right: 1px solid var(--line);
    padding: 14px 10px;
    display: flex;
    flex-direction: column;
    gap: 6px;
    min-width: 0;
    overflow: auto;
  }

  .brand {
    display: flex;
    align-items: center;
    gap: 9px;
    font-weight: 700;
    padding: 0 6px 12px;
  }

  .logo {
    width: 18px;
    height: 18px;
    border-radius: 5px;
    background: linear-gradient(135deg, var(--purple-2), var(--purple-5));
    box-shadow: 0 0 0 3px var(--accent-soft);
  }

  .label {
    font-size: var(--fs-xs);
    text-transform: uppercase;
    letter-spacing: .06em;
    padding: 0 6px;
  }

  ul {
    list-style: none;
    margin: 0;
    padding: 0;
  }

  li {
    display: flex;
    align-items: center;
  }

  .label {
    display: flex;
    align-items: center;
    justify-content: space-between;
    gap: 6px;
  }

  .order {
    text-transform: none;
    letter-spacing: normal;
    font-size: var(--fs-xs);
    padding: 1px 4px;
    max-width: 60%;
  }

  .pname {
    display: flex;
    align-items: center;
    gap: 6px;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .dot {
    flex: none;
    width: 7px;
    height: 7px;
    border-radius: 50%;
    background: var(--accent);
  }

  .where {
    display: block;
    font-size: var(--fs-xs);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .project {
    flex: 1;
    min-width: 0;
    text-align: left;
    border-color: transparent;
    background: transparent;
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .project.active {
    background: var(--accent-soft);
    color: var(--accent-text);
    border-color: var(--accent-line);
  }

  .project.active .where {
    color: var(--muted); /* (faint isn't readable on the picked project's tint) */
  }

  .x {
    visibility: hidden;
    padding: 2px 6px;
  }

  li:hover .x {
    visibility: visible;
  }

  .addbtn {
    margin-top: 4px;
    background: transparent;
    border-style: dashed;
    color: var(--muted);
  }

  .add {
    display: grid;
    gap: 6px;
  }

  .row {
    display: flex;
    gap: 6px;
    justify-content: flex-end;
  }

  .small {
    font-size: var(--fs-xs);
  }

  .error {
    color: var(--danger);
  }
</style>
