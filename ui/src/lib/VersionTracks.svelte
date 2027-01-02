<script lang="ts">
  // A set's tracks as they were in a version, in History: each can be
  // brought back into the song as it is now (the other tracks stay). A
  // group brings the tracks in it. Undo in the message takes it back.
  import { help } from './hint.svelte'
  import { api } from './api'
  import { ago, dateTime, title } from './format'
  import { app } from './state.svelte'
  import type { TrackChange, Version, VersionTrack } from './types'

  let { version, set, onpick }: { version: Version; set: string; onpick?: (id: string) => void } = $props()

  let list = $state<VersionTrack[] | null>(null)
  let failed = $state('')
  let asking = $state('') // the track whose Bring back is open
  let changed = $state<Record<string, TrackChange['changed']>>({}) // the version that last changed each

  $effect(() => {
    const v = version.id
    const s = set
    list = null
    failed = ''
    asking = ''
    changed = {}
    api.tracks(app.project, v, s).then(r => { if (v === version.id && s === set) list = r.tracks },
      e => { failed = (e as Error).message || 'The tracks couldn’t be read' })
    api.blame(app.project, v, s).then(ts => {
      if (v === version.id && s === set) changed = Object.fromEntries(ts.map(t => [t.id, t.changed]))
    }, () => {}) // (who changed it is extra: the list stands without it)
  })

  const name = (v: Version) => title(v.message) || dateTime(v.time)
  const KIND: Record<string, string> = { MidiTrack: 'MIDI', AudioTrack: 'Audio', GroupTrack: 'Group', ReturnTrack: 'Return' }
  const inside = (t: VersionTrack) => !!t.group
  /** When a track last changed, counted in versions back from this one
   * (the History list's order), else by time. */
  function when(c: TrackChange['changed']): string {
    if (c.version === version.id) return 'changed here'
    const list = app.allVersions.length ? app.allVersions : app.versions
    const a = list.findIndex(v => v.id === version.id), b = list.findIndex(v => v.id === c.version)
    if (a >= 0 && b > a) return b - a === 1 ? 'changed 1 version before' : `changed ${b - a} versions before`
    return `changed ${ago(c.time, app.now)}`
  }

  async function bring(t: VersionTrack, keepBoth: boolean) {
    asking = ''
    const r = await app.act(`Bringing back ${t.name}`, () => api.bring(app.project, version.id, set, t.id, keepBoth), undefined,
      { action: 'bring', body: { ref: version.id, set, track: t.id, keep_both: keepBoth } }).catch(() => undefined)
    if (r) app.discarded(r.copy ? `Added a copy of “${t.name}” from “${name(version)}”` : `Brought back “${t.name}” from “${name(version)}”`)
  }
</script>

{#if failed}
  <p class="faint small">{failed}</p>
{:else if !list}
  <p class="faint small">Reading the tracks…</p>
{:else}
  <ul class="tracks" aria-label="Tracks in {set} in this version">
    {#each list as t (t.id)}
      <li class:inside={inside(t)}>
        <div class="row">
          <span class="about">
            <span class="tname" use:help={`${KIND[t.kind] ?? t.kind} track`}>{t.name}</span>
            {#if !t.here}<span class="faint small">not in your song now</span>{/if}
            {#if changed[t.id]}
              {@const c = changed[t.id]}
              <button class="link small who" disabled={!onpick || c.version === version.id} onclick={() => onpick?.(c.version)}
                use:help={`Last changed in “${c.title || dateTime(c.time)}”, ${ago(c.time, app.now)}, by ${c.author}: click to see it`}>{when(c)}</button>
            {/if}
          </span>
          <button class="ghost tiny" class:row-tools={asking !== t.id} aria-expanded={asking === t.id} disabled={!!app.working}
            onclick={() => (asking = asking === t.id ? '' : t.id)}
            use:help={'Put this track back as it was in this version; the other tracks stay'}>Bring back…</button>
        </div>
        {#if asking === t.id}
          <div class="ask" role="group" aria-label="Bring back {t.name}">
            <p class="small" use:help={'Your other tracks stay as they are.'}>Bring back “{t.name}”{t.kind === 'GroupTrack' ? ' and its tracks' : ''} from “{name(version)}”?</p>
            <div class="buttons">
              <button class="primary tiny" disabled={!!app.working} onclick={() => bring(t, false)}>Bring back</button>
              {#if t.here}
                <button class="tiny" disabled={!!app.working} onclick={() => bring(t, true)}
                  title="Add it as a copy, “{t.name} (from {name(version)})”, and keep today’s track too">Keep both</button>
              {/if}
              <button class="ghost tiny" onclick={() => (asking = '')}>Cancel</button>
            </div>
          </div>
        {/if}
      </li>
    {/each}
  </ul>
{/if}

<style>
  .tracks {
    list-style: none;
    margin: 6px 0 0;
    padding: 0;
  }

  .tracks li {
    padding: 2px 0;
  }

  .tracks li.inside {
    padding-left: 18px;
  }

  /* The kind, the name with when it last changed under it, then Bring back…:
     nothing wraps onto a line of its own in a narrow window. */
  .row {
    display: grid;
    grid-template-columns: minmax(0, 1fr) auto;
    gap: 2px 8px;
    align-items: center;
  }

  .about {
    min-width: 0;
    display: flex;
    flex-wrap: wrap;
    align-items: baseline;
    column-gap: 8px;
  }

  .tname {
    overflow-wrap: anywhere;
  }

  .who {
    color: var(--muted);
    border: 0;
    background: transparent;
    padding: 0;
    text-align: left;
  }

  .who:not(:disabled) {
    cursor: pointer;
    text-decoration: underline;
    text-decoration-color: var(--line);
  }

  .ask {
    margin: 4px 0 6px 52px;
    padding: 8px 10px;
    border: 1px solid var(--line);
    border-radius: 8px;
    background: var(--panel-2);
  }

  .ask p {
    margin: 0 0 6px;
  }

  .buttons {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
  }
</style>
