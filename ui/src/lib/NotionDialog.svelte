<script lang="ts">
  // Notion (optional): Connect with Notion, find (or make) Music Projects,
  // link the song to its page, and its choices. Under Advanced: a personal
  // access token instead, and templates of your own. Nothing reaches Notion
  // until you connect.
  import Modal from './Modal.svelte'
  import { api } from './api'
  import { app } from './state.svelte'
  import type { NotionProfile, NotionSong } from './types'

  let { onclose }: { onclose: () => void } = $props()

  let busy = $state('')
  let failed = $state('')
  let signInUrl = $state('') // a sign-in under way: the address, if the browser didn't open
  let found = $state<boolean | null>(null) // the template in the workspace
  let songs = $state<NotionSong[] | null>(null)
  let suggested = $state('')
  let asking = $state(false) // "Create SONG in Music Projects?"
  let advanced = $state(false)
  let token = $state('')
  let profiles = $state<NotionProfile[]>([])
  let profile = $state('') // '' is Music Projects
  let mine = $state('')
  let describeDb = $state('')
  let described = $state('')

  const n = $derived(app.notion)
  const connected = $derived(!!n?.connection.connected)
  const link = $derived(n?.link)
  const workspace = $derived(n?.connection.workspace || 'your Notion workspace')
  const templateName = $derived(profile || 'Music Projects')

  async function run<T>(what: string, fn: () => Promise<T>): Promise<T | undefined> {
    busy = what
    failed = ''
    try {
      return await fn()
    } catch (e) {
      failed = (e as Error).message
      return undefined
    } finally {
      busy = ''
    }
  }

  async function reload() {
    app.notion = await api.notion(app.project).catch(() => app.notion)
  }

  $effect(() => {
    void reload()
  })

  // After connecting: is the template there, and which page is this song?
  $effect(() => {
    if (connected && !link && found === null && !busy) void look()
  })

  async function look() {
    const t = await run('Looking in Notion', () => api.notionTemplate(app.project, false, profile))
    if (!t) return
    found = t.found
    if (found) await loadSongs()
  }

  async function loadSongs() {
    const s = await run('Reading the songs', () => api.notionSongs(app.project))
    if (s) {
      songs = s.songs
      suggested = s.suggested
    }
  }

  async function connect() {
    const r = await run('Opening Notion', () => api.notionConnect())
    if (!r) return
    signInUrl = r.url
    // Wait for the sign-in in the browser (up to 15 minutes).
    const until = Date.now() + 15 * 60 * 1000
    while (Date.now() < until && signInUrl) {
      await new Promise(res => setTimeout(res, 2000))
      await reload()
      if (app.notion?.connection.connected) {
        signInUrl = ''
        found = null
        return
      }
    }
  }

  async function makeTemplate() {
    const t = await run('Making Music Projects in Notion', () => api.notionTemplate(app.project, true))
    if (t) {
      found = true
      await loadSongs()
    }
  }

  async function linkTo(page: string, create = false) {
    asking = false
    const r = await run(create ? 'Making the song’s page' : 'Linking', () =>
      api.notionLink(app.project, page, create, profile))
    if (!r) return
    await reload()
    app.tasks = await api.tasks(app.project).catch(() => app.tasks)
    app.toast('ok', `Linked to ${r.link?.title} in Notion` + (r.sync.added ? `: ${r.sync.added} task${r.sync.added === 1 ? '' : 's'} from Notion` : ''))
  }

  async function unlink() {
    if (await run('Unlinking', () => api.notionUnlink(app.project)) === undefined) return
    found = null
    songs = null
    await reload()
  }

  async function setChoice(s: { comments?: boolean; milestones?: boolean }) {
    await run('Saving', () => api.notionSet(app.project, s))
    await reload()
  }

  async function disconnect() {
    if (await run('Disconnecting', () => api.notionDisconnect()) === undefined) return
    found = null
    songs = null
    await reload()
  }

  async function useToken(e: Event) {
    e.preventDefault()
    if (!token.trim()) return
    const t = token
    token = ''
    if (await run('Checking the token with Notion', () => api.notionToken(t.trim())) === undefined) return
    found = null
    await reload()
  }

  $effect(() => {
    if (advanced && !profiles.length) api.notionProfiles().then(r => (profiles = r.profiles), () => {})
  })

  async function saveMine() {
    let p: unknown
    try {
      p = JSON.parse(mine)
    } catch {
      failed = 'That isn’t JSON: start from Music Projects below and change the names.'
      return
    }
    const r = await run('Saving the template', () => api.notionSaveProfile(p))
    if (r) {
      profiles = (await api.notionProfiles()).profiles
      profile = r.profile.name
      found = null
    }
  }

  async function describe(e: Event) {
    e.preventDefault()
    const r = await run('Reading the database', () => api.notionDescribe(describeDb.trim()))
    if (r) described = Object.entries(r.databases[0].props).map(([k, v]) => `${k}: ${v.type}${v.options?.length ? ` (${v.options.join(', ')})` : ''}`).join('\n')
  }

  const when = (iso?: string) => (iso ? new Date(iso).toLocaleString() : '')
</script>

<Modal label="Notion" {onclose} width={600}>
  <h2>Notion</h2>

  {#if !n}
    <p class="muted">Looking…</p>
  {:else if !connected}
    <p class="muted small">Link this song to its page in Notion: its <b>Studio Tasks</b> become the song's tasks here,
      ticking one off ticks it in Notion, and each version you save adds a note to the song's page. Optional: nothing
      is sent to Notion until you connect.</p>
    {#if signInUrl}
      <p class="small" role="status">Finish in your browser: choose the workspace and click <b>Allow</b>. Didn't
        open? <a href={signInUrl} target="_blank" rel="noreferrer">Open Notion's sign-in</a>.</p>
      <button class="ghost" onclick={() => (signInUrl = '')}>Cancel</button>
    {:else}
      <button class="primary" disabled={!!busy} onclick={connect}>Connect with Notion</button>
    {/if}
  {:else if link}
    <p class="small">This song is linked to <b>{link.title}</b> in {link.workspace || workspace}.
      {#if link.synced_at}<span class="faint">Last synced {when(link.synced_at)}.</span>{/if}</p>
    {#if n.waiting}<p class="small faint">{n.waiting} change{n.waiting === 1 ? '' : 's'} waiting to go to Notion.</p>{/if}
    {#if link.last_error}<p class="small error" role="alert">Sync paused: {link.last_error.message}</p>{/if}
    <div class="row">
      <button class="primary" disabled={!!busy || app.notionSyncing} onclick={() => app.syncNotion()}>
        {app.notionSyncing ? 'Syncing…' : 'Sync now'}</button>
      <button class="ghost" disabled={!!busy} onclick={unlink}>Unlink</button>
    </div>
    <fieldset>
      <legend class="small">What goes to Notion</legend>
      <label class="small"><input type="checkbox" checked disabled /> Tasks: added, ticked off and renamed</label>
      <label class="small"><input type="checkbox" checked={link.comments} disabled={!!busy}
        onchange={e => setChoice({ comments: (e.target as HTMLInputElement).checked })} />
        A comment on the song's page for each version you save</label>
      <label class="small"><input type="checkbox" checked={link.milestones} disabled={!!busy}
        onchange={e => setChoice({ milestones: (e.target as HTMLInputElement).checked })} />
        Milestone tags move the song's card (Mix → Mixing, Master → Mastering, Released → Released)</label>
    </fieldset>
  {:else}
    <p class="small">Connected to <b>{workspace}</b>.</p>
    {#if found === false}
      <p class="small">{templateName} isn't in {workspace} yet.</p>
      {#if !profile}
        <p class="small muted">DAW Commit can make it for you: a <b>Music Projects</b> page with Music Projects &amp;
          Releases, Studio Tasks and Assets &amp; Tools, ready for your songs.</p>
        <button class="primary" disabled={!!busy} onclick={makeTemplate}>Make Music Projects in Notion</button>
      {/if}
    {:else if songs}
      {@const match = songs.find(s => s.match)}
      {#if match && !asking}
        <p class="small">Is this song <b>{match.title}</b> in Notion?</p>
        <button class="primary" disabled={!!busy} onclick={() => linkTo(match.id)}>Link to {match.title}</button>
      {:else if !asking}
        <p class="small">There's no page called {suggested} in {templateName}.</p>
        <button class="primary" disabled={!!busy} onclick={() => (asking = true)}>Create {suggested}…</button>
      {/if}
      {#if asking}
        <div class="ask" role="alertdialog" aria-label="Create the song in Notion">
          <p class="small">Create <b>{suggested}</b> in {templateName}? It gets Status <b>Idea</b> and Project Type
            <b>Song</b>; everything else is left empty.</p>
          <div class="row">
            <button class="primary" disabled={!!busy} onclick={() => linkTo('', true)}>Create {suggested}</button>
            <button class="ghost" onclick={() => (asking = false)}>Cancel</button>
          </div>
        </div>
      {/if}
      {#if songs.filter(s => !s.match).length}
        <details>
          <summary class="small">Or pick another song</summary>
          <ul class="songs">
            {#each songs.filter(s => !s.match) as s (s.id)}
              <li><button class="ghost" disabled={!!busy} onclick={() => linkTo(s.id)}>{s.title}</button>
                {#if s.status}<span class="faint small">{s.status}</span>{/if}</li>
            {/each}
          </ul>
        </details>
      {/if}
    {/if}
  {/if}

  {#if busy}<p class="small faint" role="status">{busy}…</p>{/if}
  {#if failed}<p class="small error" role="alert">{failed}</p>{/if}

  <button class="ghost fold" aria-expanded={advanced} onclick={() => (advanced = !advanced)}>
    {advanced ? '▾' : '▸'} Advanced
  </button>
  {#if advanced}
    <section class="advanced">
      {#if !connected}
        <form onsubmit={useToken}>
          <label class="small" for="notion-token">Connect with a personal access token instead (make one at
            notion.so/developers/tokens; it acts as you, for up to a year)</label>
          <div class="row">
            <input id="notion-token" type="password" autocomplete="off" bind:value={token} placeholder="ntn_…" />
            <button type="submit" disabled={!!busy || !token.trim()}>Connect</button>
          </div>
        </form>
      {/if}
      <label class="small" for="notion-profile">Template</label>
      <select id="notion-profile" bind:value={profile} onchange={() => { found = null; songs = null }}>
        {#each profiles as p (p.name)}
          <option value={p.name === 'Music Projects' ? '' : p.name}>{p.name}</option>
        {/each}
      </select>
      <details>
        <summary class="small">Make your own template</summary>
        <p class="small muted">Name your databases and properties. Start from Music Projects, change the names to
          yours, and save it with a new name. Anything you leave out isn't used.</p>
        <textarea rows="10" aria-label="Your template (JSON)" bind:value={mine}
          placeholder={JSON.stringify(profiles[0] ?? {}, null, 1)}></textarea>
        <div class="row">
          <button class="ghost" onclick={() => (mine = JSON.stringify({ ...(profiles[0] ?? {}), name: 'My template' }, null, 1))}>Start from Music Projects</button>
          <button disabled={!!busy || !mine.trim()} onclick={saveMine}>Save template</button>
        </div>
        {#if connected}
          <form onsubmit={describe}>
            <div class="row">
              <input aria-label="A database's name" bind:value={describeDb} placeholder="A database's name, to see its properties" />
              <button type="submit" disabled={!!busy || !describeDb.trim()}>Show</button>
            </div>
          </form>
          {#if described}<pre class="small">{described}</pre>{/if}
        {/if}
      </details>
      {#if connected}
        <button class="ghost" disabled={!!busy} onclick={disconnect}>Disconnect Notion</button>
      {/if}
    </section>
  {/if}
  <div class="end"><button onclick={onclose}>Close</button></div>
</Modal>

<style>
  h2 {
    margin: 0 0 6px;
  }

  .row {
    display: flex;
    gap: 8px;
    align-items: center;
    flex-wrap: wrap;
    margin: 6px 0;
  }

  .row input {
    flex: 1;
    min-width: 160px;
  }

  fieldset {
    border: 0;
    margin: 10px 0 0;
    padding: 0;
    display: grid;
    gap: 4px;
  }

  legend {
    color: var(--muted);
    margin-bottom: 4px;
  }

  .ask {
    border: 1px solid var(--line);
    border-radius: 8px;
    padding: 8px 10px;
    margin: 8px 0;
  }

  .songs {
    list-style: none;
    margin: 6px 0 0;
    padding: 0;
    display: grid;
    gap: 2px;
    max-height: 180px;
    overflow: auto;
  }

  .fold {
    display: block;
    margin-top: 12px;
    padding-left: 0;
  }

  .advanced {
    display: grid;
    gap: 8px;
    margin-top: 6px;
  }

  textarea {
    width: 100%;
    font-family: ui-monospace, monospace;
    font-size: var(--fs-sm);
  }

  pre {
    white-space: pre-wrap;
    margin: 4px 0 0;
  }

  .end {
    display: flex;
    justify-content: flex-end;
    margin-top: 14px;
  }

  .small {
    font-size: var(--fs-sm);
  }
</style>
