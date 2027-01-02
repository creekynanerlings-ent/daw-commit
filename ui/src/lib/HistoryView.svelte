<script lang="ts">
  import { help } from './hint.svelte'
  import AudioPlayer from './AudioPlayer.svelte'
  import BackupDialog from './BackupDialog.svelte'
  import FileHistory from './FileHistory.svelte'
  import FileDetails from './FileDetails.svelte'
  import SetChanges from './SetChanges.svelte'
  import SongChanges from './SongChanges.svelte'
  import UndoDialog from './UndoDialog.svelte'
  import VersionLabels from './VersionLabels.svelte'
  import VersionTracks from './VersionTracks.svelte'
  import Menu, { type MenuItem } from './Menu.svelte'
  import { api } from './api'
  import { branchColors, layout } from './graph'
  import { AUDIO, STATUS_WORD, ago, dateTime, details, formats, isMerge, short, songChanged, title } from './format'
  import { AppState, app } from './state.svelte'
  import { listening } from './listen.svelte'
  import type { Change, DiffFile, Version } from './types'

  const SEARCH_WAIT_MS = 300 // after typing stops
  const SEARCH_AGAIN_MS = 3000 // while versions are still being summarized
  const SUMMARIES_AGAIN_MS = 4000

  let selected = $state<Version | null>(null)
  // Narrow (the plug-in's window made small): the list, then a version's
  // details in its place, with Back.
  let width = $state(900)
  // One column below 640 px, back to two only above 664 px (0: not measured yet).
  // The gap is wider than a scrollbar: the two-column layout can show one, and
  // the width it takes would otherwise flip the layout back and forth for ever.
  let narrow = $state(false)
  $effect(() => {
    if (width > 0 && width < 640) narrow = true
    else if (width > 664) narrow = false
  })
  // What it changed (dcm show: moves paired), each with the set's and
  // lines' details from the diff.
  let files = $state<(Change & Partial<DiffFile>)[] | null>(null)
  let fileOpen = $state('') // the file whose history shows
  let tracksOpen = $state('') // the set whose tracks show
  let loadingDiff = $state(false)
  let undoing = $state<Version | null>(null)
  let backingUp = $state<Version | null>(null)

  async function pick(v: Version) {
    selected = v
    files = null
    fileOpen = ''
    tracksOpen = ''
    loadingDiff = true
    try {
      // (the first version has nothing before it: it added everything)
      const [shown, diff] = await Promise.all([
        api.show(app.project, v.id).then(r => {
          if (r.version.summary) summaries = { ...summaries, [v.id]: r.version.summary }
          return r.changes
        }, () => null),
        v.parents.length ? api.diff(app.project, v.parents[0], v.id).catch(() => []) : Promise.resolve([] as DiffFile[]),
      ])
      if (selected?.id !== v.id) return
      const detail = new Map(diff.map(f => [f.path, f]))
      // (no answer from show: the diff's list, without moves paired)
      files = (shown ?? diff.map(f => ({ ...f, status: f.status as Change['status'] })))
        .map(c => ({ ...detail.get(c.path), ...c }))
    } finally {
      loadingDiff = false
    }
  }

  async function gotoVersion(v: Version) {
    const latest = app.versions[0]?.id === v.id
    await app.act('Going to that version', () => api.goto(app.project, latest ? 'latest' : v.id), m => AppState.moveNote(m),
      { action: 'goto', body: { ref: latest ? 'latest' : v.id } })
  }

  let here = $derived(app.status?.version ?? '')

  // Opened from somewhere else at a version (a task's "from" link).
  $effect(() => {
    const id = app.showVersion
    if (!id) return
    const v = app.allVersions.find(x => x.id === id) ?? app.versions.find(x => x.id === id)
    if (!v) return
    app.showVersion = ''
    every = true
    showHidden = showHidden || !!v.hidden
    void pick(v)
  })

  // The tree: every branch (or just this one), lanes beside the versions.
  let every = $state(true)
  let milestones = $state(false) // only the versions with a milestone tag
  let starredOnly = $state(false)
  let showHidden = $state(false) // hidden versions too (dimmed)
  let scoped = $derived(every && app.allVersions.length ? app.allVersions : app.versions)
  let anyTagged = $derived(scoped.some(v => v.tags?.some(t => app.isMilestone(t))))
  let anyStarred = $derived(scoped.some(v => v.star))
  let hiddenCount = $derived(scoped.filter(v => v.hidden).length)
  $effect(() => {
    if (!anyTagged) milestones = false
    if (!anyStarred) starredOnly = false
    if (!hiddenCount) showHidden = false
  })

  // Finding a version: words (the engine looks in names, details, notes,
  // tags, tasks ticked in it and summaries), and when it was saved.
  // The engine searches only what it has worked out: while versions are
  // still being summarized, the search runs again to take them in.
  let query = $state('')
  let matched = $state<Set<string> | null>(null) // the versions the words match (null: no search)
  let searching = $state(false)
  let notYet = $state(0) // versions not summarized yet, so the search may miss them
  let again = $state(0) // bumped to search again
  $effect(() => {
    const q = query.trim()
    const project = app.project
    const all = every
    void app.versions // (again after a save, or a tag or note changed)
    void again
    if (!q) {
      matched = null
      searching = false
      notYet = 0
      return
    }
    const stop = new AbortController() // (a newer search: this one's answer is never used)
    let retry: ReturnType<typeof setTimeout> | undefined
    const t = setTimeout(() => {
      searching = true
      api.history(project, { search: q, all, n: 1000 }, stop.signal).then(r => {
        if (stop.signal.aborted) return // (a newer search took over)
        matched = new Set(r.versions.map(v => v.id))
        notYet = r.unsummarized
        searching = false
        if (r.unsummarized) retry = setTimeout(() => again++, SEARCH_AGAIN_MS)
      }, () => {
        if (!stop.signal.aborted) searching = false
      })
    }, SEARCH_WAIT_MS)
    return () => {
      clearTimeout(t)
      clearTimeout(retry)
      stop.abort()
    }
  })
  let when = $state<'any' | 'week' | 'month' | 'pick'>('any')
  let since = $state('') // YYYY-MM-DD, with "Pick dates…"
  let until = $state('')
  const day = (t: string) => {
    const d = new Date(t)
    return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`
  }
  function inTime(v: Version): boolean {
    if (when === 'any') return true
    if (when === 'pick') {
      const d = day(v.time)
      return (!since || d >= since) && (!until || d <= until)
    }
    return app.now.getTime() - new Date(v.time).getTime() <= (when === 'week' ? 7 : 30) * 86_400_000
  }
  let filtering = $derived(milestones || starredOnly || when !== 'any' || !!query.trim())
  let shown = $derived(scoped.filter(v =>
    (showHidden || !v.hidden || v.id === here) && (!milestones || v.tags?.some(t => app.isMilestone(t))) && (!starredOnly || v.star)
    && (matched === null || !query.trim() || matched.has(v.id)) && inTime(v)))
  let summaries = $state<Record<string, string>>({}) // worked out since the history was read
  const summaryOf = (v: Version) => formats(v.summary ?? summaries[v.id] ?? '')

  // The engine works out summaries in the background: while the list still
  // lacks some, read them again now and then.
  let lacking = $derived(scoped.some(v => v.parents.length && !summaryOf(v)))
  $effect(() => {
    if (!lacking) return
    const project = app.project
    const all = every
    const stop = new AbortController()
    const t = setInterval(() => {
      api.history(project, { n: 300, all }, stop.signal).then(r => {
        const add: Record<string, string> = {}
        if (stop.signal.aborted) return
        for (const v of r.versions) if (v.summary && !summaries[v.id]) add[v.id] = v.summary
        if (Object.keys(add).length) summaries = { ...summaries, ...add }
      }, () => {})
    }, SUMMARIES_AGAIN_MS)
    return () => {
      clearInterval(t)
      stop.abort()
    }
  })

  async function mark(v: Version, what: 'star' | 'hide', on: boolean) {
    const verb = what === 'star' ? (on ? 'Starring it' : 'Taking the star off') : on ? 'Hiding it' : 'Showing it again'
    await app.act(verb, () => (what === 'star' ? api.star : api.hide)(app.project, v.id, !on),
      what === 'hide' ? () => (on ? 'Hidden from history: “Show hidden” brings it back' : 'Back in history') : undefined)
      .catch(() => {})
  }

  async function restore(v: Version, path: string) {
    const r = await app.act('Restoring the file', () => api.restore(app.project, v.id, [path]), undefined,
      { action: 'restore', body: { ref: v.id, paths: [path] } }).catch(() => undefined)
    if (r) app.discarded(`Restored ${path} from “${title(v.message) || dateTime(v.time)}”`)
  }
  let graph = $derived(layout(shown))
  let colorOf = $derived(branchColors(app.allVersions.length ? app.allVersions : shown))
  let byId = $derived(new Map(app.allVersions.concat(app.versions).map(v => [v.id, v])))
  // The picked version as last read: its tags and note change in place.
  let current = $derived(selected ? (byId.get(selected.id) ?? selected) : null)

  $effect(() => {
    if (selected && !shown.some(v => v.id === selected?.id)) selected = null // (hidden by "This branch")
  })
  let branched = $derived(new Set(shown.map(v => v.made_on || 'main')).size > 1)
  // The filters beside the search (when, which branches, milestones, stars,
  // hidden): folded away until asked for, and open while one is in use.
  let filtersOpen = $state(false)
  let filtersOn = $derived([milestones, starredOnly, when !== 'any', !every && branched, showHidden].filter(Boolean).length)
  let showFilters = $derived(filtersOpen || filtersOn > 0)

  const LANE = 12 // px between lanes
  const DOT = 20 // the dot's height in a row (3px above it): level with the title
  const x = (k: number) => 7 + k * LANE

  /** Where a version came from, in words: a branch's start, or a merge. */
  function origin(v: Version): string {
    const on = v.made_on || 'main'
    const p = v.parents.map(id => byId.get(id))
    if (p.length > 1 && p[1]) return `Merged ${p[1].made_on || 'main'} into ${on}`
    if (p[0] && (p[0].made_on || 'main') !== on) return `Started ${on} from “${title(p[0].message) || dateTime(p[0].time)}” on ${p[0].made_on || 'main'}`
    return ''
  }

  // A version's other actions, in its ⋯: Go to this version is the one to do.
  let versionMenu = $derived.by((): MenuItem[] => {
    const v = selected
    if (!v) return []
    const items: MenuItem[] = [{ label: 'Back up this version…', run: () => (backingUp = v), disabled: !!app.working,
      hint: 'Save this version as a Live Set you can open any time' }]
    if (v.parents.length && !app.status?.on_older_version && app.versions.some(x => x.id === v.id))
      items.push({ label: 'Undo this version', run: () => (undoing = v), disabled: !!app.working,
        hint: 'A new version that takes back what this one changed; everything after it stays' })
    return items
  })
</script>

<section class="history" class:narrow class:picked={!!selected} bind:clientWidth={width}>
  <div class="list">
  {#if scoped.length > 1 || query}
    <div class="find">
      <input type="search" aria-label="Search versions" placeholder="Search names, notes, tags…" bind:value={query} />
      <button class="ghost filter-toggle" aria-expanded={showFilters}
        onclick={() => (filtersOpen = !filtersOpen)}
        use:help={filtersOn ? 'Turn the filters off to fold them away' : 'When it was saved, which branches, milestones, stars'}
        >Filter{filtersOn ? ` (${filtersOn})` : ''}</button>
    </div>
    {#if showFilters}
    <div class="find">
      <select aria-label="When it was saved" bind:value={when}>
        <option value="any">Any time</option>
        <option value="week">Past week</option>
        <option value="month">Past month</option>
        <option value="pick">Pick dates…</option>
      </select>
    </div>
    {/if}
    {#if query.trim() && (searching || notYet)}
      <p class="faint search-note" role="status">
        {searching ? 'Searching…' : `Still summarizing ${notYet} version${notYet === 1 ? '' : 's'}: more may match.`}
      </p>
    {/if}
    {#if when === 'pick'}
      <div class="dates">
        <label>From <input type="date" bind:value={since} max={until || undefined} /></label>
        <label>to <input type="date" bind:value={until} min={since || undefined} /></label>
      </div>
    {/if}
  {/if}
  {#if showFilters && ((app.allVersions.length && (branched || !every)) || anyTagged || anyStarred || hiddenCount)}
    <div class="scope">
      {#if app.allVersions.length && (branched || !every)}
        <div class="group" role="radiogroup" aria-label="Which versions">
          <button role="radio" aria-checked={every} class:picked={every} onclick={() => (every = true)}>All branches</button>
          <button role="radio" aria-checked={!every} class:picked={!every} onclick={() => (every = false)}>This branch</button>
        </div>
      {/if}
      <div class="group">
        {#if anyTagged}
          <button aria-pressed={milestones} class:picked={milestones} onclick={() => (milestones = !milestones)}>Milestones only</button>
        {/if}
        {#if anyStarred}
          <button aria-pressed={starredOnly} class:picked={starredOnly} onclick={() => (starredOnly = !starredOnly)}>★ Starred</button>
        {/if}
        {#if hiddenCount}
          <button aria-pressed={showHidden} class:picked={showHidden} onclick={() => (showHidden = !showHidden)}>Show hidden ({hiddenCount})</button>
        {/if}
      </div>
    </div>
  {/if}
  <ol class="versions">
    {#each shown as v, i (v.id)}
      {@const row = graph.rows[i]}
      <li class:hidden-row={v.hidden}>
        <button class="version" class:active={selected?.id === v.id} onclick={() => pick(v)}
          style:padding-left="{x(graph.width - 1) + 16}px">
          <svg class="tree" width={x(graph.width - 1) + 7} aria-hidden="true">
            {#each row.up as s}
              <line x1={x(s.from)} y1="0" x2={x(s.to)} y2={DOT} style:stroke="var(--lane-{s.color})" />
            {/each}
            {#each row.down as s}
              <line x1={x(s.from)} y1={DOT} x2={x(s.to)} y2="100%" style:stroke="var(--lane-{s.color})" />
            {/each}
            <circle cx={x(row.lane)} cy={DOT} r={v.id === here ? 5 : 4} class:merge={isMerge(v)} class:here={v.id === here}
              style:--c="var(--lane-{row.color})" />
          </svg>
          <span class="main">
            <span class="title">{title(v.message) || '(no message)'}</span>
            {#if summaryOf(v)}<span class="summary faint">{summaryOf(v)}</span>{/if}
            <span class="meta faint">
              {v.author}, {ago(v.time, app.now)}
              {#if v.branches?.length}
                {#each v.branches as b}<span class="tag" style:--c="var(--lane-{colorOf(b)})">{b}</span>{/each}
              {/if}
              {#if v.id === here}<span class="tag here">you are here</span>{/if}
              {#each (v.tags ?? []).filter(t => app.isMilestone(t)) as t}<span class="milestone" style:--c={app.colorOf('milestones', t) || null}><span aria-hidden="true">⚑ </span>{t}</span>{/each}
              {#each (v.tags ?? []).filter(t => !app.isMilestone(t)) as t}<span class="word">{t}</span>{/each}
              {#if v.tasks_done?.length}<span class="todo-count" use:help={'Tasks ticked off in this version'}>✓ {v.tasks_done.length}<span class="sr">tasks ticked off</span></span>{/if}
              {#if v.hidden}<span class="faint">, hidden</span>{/if}
            </span>
          </span>
        </button>
        <button class="star ghost" class:on={v.star} aria-pressed={!!v.star} disabled={!!app.working}
          aria-label="Star “{title(v.message) || short(v.id)}”" title={v.star ? 'Take the star off' : 'Star this version'}
          onclick={() => mark(v, 'star', !v.star)}>{v.star ? '★' : '☆'}</button>
      </li>
    {:else}
      <li class="muted empty">{filtering ? 'No versions match.' : milestones ? 'No milestones here.' : 'No versions yet: save your first one from the Changes tab.'}</li>
    {/each}
  </ol>
  </div>

  <aside class="detail">
    {#if selected && current}
      {#if narrow}<button class="ghost back" onclick={() => (selected = null)}>← All versions</button>{/if}
      <h2>{title(selected.message)}</h2>
      {#if details(selected.message)}<p class="body">{details(selected.message)}</p>{/if}
      <p class="faint meta">
        {selected.author}, {dateTime(selected.time)}
        <span class="marks">
          <button class="ghost tiny" aria-pressed={!!current.star} disabled={!!app.working}
            onclick={() => current && mark(current, 'star', !current.star)}>{current.star ? '★ Starred' : '☆ Star'}</button>
          <button class="ghost tiny" disabled={!!app.working || (!current.hidden && current.id === here)}
            use:help={current.hidden ? 'Show it in history again' : current.id === here ? 'You’re on this version' : 'Leave it out of history (nothing is deleted)'}
            onclick={() => current && mark(current, 'hide', !current.hidden)}>{current.hidden ? 'Show in history' : 'Hide'}</button>
        </span>
      </p>
      {#if summaryOf(current)}<p class="in-short"><span class="faint">In short:</span> {summaryOf(current)}</p>{/if}
      {#if origin(selected)}<p class="origin">{origin(selected)}</p>{/if}
      <div class="actions">
        <button class="primary" disabled={selected.id === here || !!app.working} onclick={() => selected && gotoVersion(selected)}>
          {selected.id === app.versions[0]?.id ? 'Go to latest' : 'Go to this version'}
        </button>
        <Menu label="More for this version" items={versionMenu} />
      </div>
      <VersionLabels version={current} part="tags" />
      <AudioPlayer />
      <h3>What it changed</h3>
      {#if loadingDiff}
        <p class="muted">Reading…</p>
      {:else if files && files.length}
        {@const song = songChanged(files)}
        {@const sets = files.filter(f => f.status !== 'deleted' && /\.als$/i.test(f.path))}
        <!-- (to listen to: what this version added or changed; in the first version, which added
             everything, the bounces and mixes, not every sample the song plays) -->
        {@const sounds = files.filter(f => f.status !== 'deleted' && AUDIO.test(f.path)
          && (!!selected?.parents.length || !/^samples\//i.test(f.path)))}
        {#if song && !selected?.parents.length}
          <!-- The first version added everything: saying so is enough. -->
          <p class="muted">The first version: the song as it was then.</p>
        {:else if song}
          <SongChanges changes={files} details={Object.fromEntries(files.filter(f => f.details).map(f => [f.path, f.details!]))} />
        {/if}
        {#if sets.length || sounds.length}
          <!-- The song's own tools: its tracks (to bring one back) and its sounds. -->
          <div class="song-tools">
            {#each sets as f (f.path)}
              <button class="ghost tiny" aria-expanded={tracksOpen === f.path}
                onclick={() => (tracksOpen = tracksOpen === f.path ? '' : f.path)}
                use:help={"This set's tracks as they were here: bring one back into your song"}>{sets.length > 1 ? `Tracks: ${f.path.split('/').pop()}` : 'Tracks'}</button>
            {/each}
            {#each sounds as f (f.path)}
              <button class="ghost tiny" disabled={listening.loading === `${selected?.id}:${f.path}`}
                onclick={() => selected && listening.add(selected.id, title(selected.message) || dateTime(selected.time), f.path, app.project)}
                use:help={listening.clips.length ? 'Listen to it here; with one already open, A/B compares them' : 'Listen to it here, without opening Live'}>{sounds.length > 1 ? `▶ ${f.path.split('/').pop()}` : '▶ Listen'}</button>
            {/each}
          </div>
          {#each sets as f (f.path)}
            {#if tracksOpen === f.path && selected}
              <VersionTracks version={selected} set={f.path} onpick={id => { const v = byId.get(id); if (v) void pick(v) }} />
            {/if}
          {/each}
        {/if}
        {#snippet fileRows()}
        {#each files as f (f.path)}
          <div class="file row">
            <div class="fname">
              <span class="st {f.status}">{STATUS_WORD[f.status] ?? f.status}</span>
              <span class="fpath">{#if f.from}<span class="faint">{f.from} → </span>{/if}{f.path}{#if f.status === 'renamed' && f.edited}<span class="faint"> (and changed)</span>{/if}</span>
              {#if f.status !== 'deleted'}
                <button class="ghost tiny row-tools" disabled={!!app.working} onclick={() => selected && restore(selected, f.path)}
                  use:help={'Put this file back as it was in this version; the rest of the song stays'}>Restore this file</button>
              {/if}
              <button class="ghost tiny" class:row-tools={fileOpen !== f.path} aria-expanded={fileOpen === f.path}
                onclick={() => (fileOpen = fileOpen === f.path ? '' : f.path)}>History of this file</button>
            </div>
            {#if fileOpen === f.path}
              <FileHistory path={f.path} onpick={id => { const v = byId.get(id); if (v) void pick(v) }} />
            {/if}
            {#if song && (/\.als$/i.test(f.path) || AUDIO.test(f.path))}
              <!-- (said above, under the song) -->
            {:else if f.details}
              <p class="fsummary muted small">{f.details.summary}</p>
              <FileDetails details={f.details} />
            {:else}
              {#if f.set_changes?.length}<SetChanges lines={f.set_changes} />{/if}
              {#if f.added || f.removed}<div class="faint small">+{f.added ?? 0} −{f.removed ?? 0} lines</div>{/if}
            {/if}
          </div>
        {/each}
        {/snippet}
        {#if song}
          <details class="files">
            <summary>{files.length === 1 ? '1 file' : `${files.length} files`}</summary>
            {@render fileRows()}
          </details>
        {:else}
          {@render fileRows()}
        {/if}
      {:else}
        <p class="muted">{selected.parents.length ? 'No file changes.' : 'The first version: the song as it was then.'}</p>
      {/if}
      <VersionLabels version={current} part="notes" />
      <details class="more">
        <summary>Details</summary>
        <p class="faint small">Version id: <span class="mono">{selected.id}</span>{#if selected.made_on}, saved on {selected.made_on}{/if}</p>
      </details>
    {:else}
      <p class="muted pick">Pick a version to see what it changed.</p>
    {/if}
  </aside>
</section>
{#if undoing}
  <UndoDialog version={undoing} onclose={() => (undoing = null)} />
{/if}
{#if backingUp}
  <BackupDialog ref={backingUp.id} id={backingUp.id} message={backingUp.message}
    branch={backingUp.made_on || app.branch} onclose={() => (backingUp = null)} />
{/if}

<style>
  .history {
    display: grid;
    grid-template-columns: minmax(260px, 2fr) 3fr;
    gap: 14px;
    min-height: 0;
  }

  .history.narrow .detail {
    border-left: 0;
    padding-left: 2px;
  }

  .history.narrow {
    grid-template-columns: 1fr;
  }

  .history.narrow.picked .list,
  .history.narrow:not(.picked) .detail {
    display: none;
  }

  .back {
    margin: -4px 0 6px -8px;
    color: var(--accent-text);
  }

  .versions {
    list-style: none;
    margin: 0;
    padding: 4px 0;
    border-top: 1px solid var(--line);
    border-bottom: 1px solid var(--line);
    overflow: auto;
    max-height: calc(100vh - 150px);
  }

  .version {
    position: relative;
    width: 100%;
    display: flex;
    gap: 10px;
    align-items: flex-start;
    text-align: left;
    border: 1px solid transparent;
    background: transparent;
    padding: 7px 34px 7px 8px; /* (room for the star on the right) */
  }

  .version.active {
    background: var(--accent-soft);
    border-color: var(--accent-line);
  }

  .list {
    display: grid;
    gap: 6px;
    align-content: start;
    min-height: 0;
  }

  .search-note {
    margin: 2px 2px 6px;
    font-size: var(--fs-sm);
  }

  .find {
    display: flex;
    gap: 6px;
  }

  .find input {
    flex: 1;
    min-width: 0;
  }

  .dates {
    display: flex;
    flex-wrap: wrap;
    gap: 8px;
    font-size: var(--fs-sm);
  }

  .versions li {
    position: relative;
  }

  .versions li.hidden-row .version {
    opacity: 0.6;
  }

  .star {
    position: absolute;
    top: 6px;
    right: 6px;
    padding: 2px 6px;
    font-size: var(--fs-lg);
    line-height: 1;
    opacity: 0.45;
  }

  .star.on {
    opacity: 1;
    color: var(--warn);
  }

  .versions li:hover .star,
  .star:focus-visible {
    opacity: 1;
  }

  .song-tools {
    display: flex;
    flex-wrap: wrap;
    gap: 4px 10px;
    margin: 6px 0;
  }

  .files {
    margin-top: 8px;
  }

  .files summary {
    cursor: pointer;
    color: var(--muted);
    font-size: var(--fs-sm);
    padding: 4px 0;
  }

  .fsummary {
    margin: 2px 0 4px;
  }

  .summary {
    font-size: var(--fs-xs);
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .marks {
    display: inline-flex;
    gap: 2px;
    margin-left: 6px;
    vertical-align: middle;
  }

  .in-short {
    margin: 4px 0 0;
  }

  .scope {
    display: flex;
    flex-wrap: wrap;
    justify-content: space-between;
    gap: 4px;
  }

  .group {
    display: flex;
    gap: 4px;
  }

  .scope button {
    font-size: var(--fs-sm);
    padding: 3px 10px;
  }

  .scope button.picked {
    background: var(--accent-soft);
    border-color: var(--accent);
    color: var(--accent-text);
  }

  .tree {
    position: absolute;
    left: 4px;
    top: -3px; /* (past the row's edges: no gaps between rows) */
    height: calc(100% + 6px);
    overflow: visible;
  }

  .tree line {
    stroke-width: 2;
    stroke-linecap: round;
  }

  .tree circle {
    fill: var(--panel);
    stroke: var(--c);
    stroke-width: 2;
  }

  .tree circle.merge {
    fill: var(--c);
    stroke: var(--panel);
    stroke-width: 1.5;
  }

  .tree circle.here {
    fill: var(--c);
    stroke: var(--text);
    stroke-width: 2;
  }

  .origin {
    margin: 4px 0 0;
    font-size: var(--fs-sm);
    color: var(--accent-text);
  }

  .main {
    display: grid;
    min-width: 0;
  }

  .title {
    overflow: hidden;
    text-overflow: ellipsis;
    white-space: nowrap;
  }

  .meta {
    font-size: var(--fs-xs);
  }

  /* A branch's name: plain text after a dot of its lane colour, like a
     track's colour in Live. (Only "you are here" and milestones are
     badges, so they're what stands out.) */
  .tag {
    display: inline-flex;
    align-items: center;
    gap: 4px;
    white-space: nowrap;
    margin-left: 8px;
    color: var(--muted);
  }

  .tag::before {
    content: '';
    width: 7px;
    height: 7px;
    border-radius: 2px;
    background: var(--c, var(--accent));
  }

  .milestone {
    display: inline-block;
    white-space: nowrap;
    margin-left: 6px;
    padding: 0 6px;
    border-radius: 8px;
    background: color-mix(in srgb, var(--c, var(--accent)) 16%, transparent);
    border: 1px solid var(--c, var(--accent-line));
    color: var(--text);
  }

  .word {
    white-space: nowrap;
    margin-left: 8px;
    color: var(--muted);
  }

  .todo-count {
    margin-left: 6px;
    white-space: nowrap;
    color: var(--muted);
  }

  .sr {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip-path: inset(50%);
  }

  .tag.here {
    padding: 0 7px;
    border-radius: 8px;
    background: var(--accent);
    color: var(--accent-ink);
  }

  .tag.here::before {
    content: none;
  }

  .detail {
    border-left: 1px solid var(--line);
    padding: 4px 4px 14px 18px;
    overflow: auto;
    max-height: calc(100vh - 150px);
  }

  h2 {
    margin: 0 0 4px;
    font-size: var(--fs-xl);
  }

  h3 {
    margin: 16px 0 6px;
    font-size: var(--fs);
    color: var(--muted);
  }

  .body {
    white-space: pre-line;
  }

  .actions {
    display: flex;
    gap: 8px;
    margin-top: 10px;
  }

  .file {
    padding: 8px 0;
    border-top: 1px solid var(--line-soft);
  }

  .fname {
    margin-bottom: 4px;
    display: flex;
    gap: 6px;
    align-items: baseline;
  }

  .fpath {
    flex: 1;
    min-width: 0;
    overflow-wrap: anywhere;
  }

  .tiny {
    font-size: var(--fs-xs);
    padding: 1px 6px;
    white-space: nowrap;
  }

  .st {
    font-size: var(--fs-xs);
    font-weight: 600;
    color: var(--mod);
  }

  .more {
    margin-top: 14px;
  }

  .more summary {
    cursor: pointer;
    color: var(--faint);
    font-size: var(--fs-sm);
  }

  .mono {
    user-select: all;
    overflow-wrap: anywhere; /* (a version id has no spaces to break at) */
  }

  .st.added { color: var(--add); }
  .st.deleted { color: var(--del); }

  .small {
    font-size: var(--fs-xs);
  }

  .empty,
  .pick {
    padding: 8px;
  }
</style>
