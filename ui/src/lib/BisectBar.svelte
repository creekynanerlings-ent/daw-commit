<script lang="ts">
  // The question while Find when it broke runs: listen in Live, then say
  // whether this version is fine. At the end, the version that broke it.
  import { help } from './hint.svelte'
  import { bisecting } from './bisect.svelte'
  import { dateTime, title } from './format'
  import { app } from './state.svelte'
  import type { Version } from './types'

  const name = (v: Version) => `“${title(v.message) || dateTime(v.time)}”`
  // (the song is at the version being checked: not when Live kept it open)
  const there = (v: Version) => !app.status?.version || v.id.startsWith(app.status.version) || app.status.version.startsWith(v.id)
  let left = $derived((bisecting.step, bisecting.search?.left() ?? 0))
</script>

{#if bisecting.active}
  <div class="bisect" role="region" aria-label="Find when it broke">
    {#if bisecting.done}
      {@const d = bisecting.done}
      <p class="lead" role="status"><b>It broke in {name(d.broke)}</b> ({dateTime(d.broke.time)}).</p>
      {#if d.unsure.length}
        <p class="small">Or in a version you skipped: {d.unsure.map(name).join(', ')}.</p>
      {/if}
      <div class="ways">
        <button class="primary" onclick={() => { app.openVersion(d.broke.id) }}>See what it changed</button>
        <button onclick={() => bisecting.stop()} disabled={!!app.working}>Back to latest</button>
      </div>
      <p class="small faint" use:help={"In History, a track's Bring back… puts it back as it was before."}>Bring back a track in History.</p>
    {:else if bisecting.at && (app.handoff || app.asking)}
      <p class="lead" role="status">Opening {name(bisecting.at)} in Live…</p>

    {:else if bisecting.at && !there(bisecting.at)}
      <p class="lead" role="status" use:help={'Live kept the song open, so nothing changed.'}>The song isn't at {name(bisecting.at)} yet.</p>
      <div class="ways">
        <button class="primary" disabled={!!app.working} onclick={() => bisecting.go()}>Try again</button>
        <button class="ghost" disabled={!!app.working} onclick={() => bisecting.stop()}>Stop</button>
      </div>
    {:else if bisecting.at}
      <p class="lead" role="status" use:help={'Play the song in Live, then answer.'}>{name(bisecting.at)}: is it fine here?</p>
      <div class="ways">
        <button class="primary" disabled={!!app.working} onclick={() => bisecting.answer('fine')}>It's fine here</button>
        <button disabled={!!app.working} onclick={() => bisecting.answer('wrong')}>It's wrong here</button>
        <button class="ghost" disabled={!!app.working} onclick={() => bisecting.answer('skip')}
          use:help={"Can't tell on this one (it doesn't open, or it's a different part): try another"}>Can't tell (skip)</button>
        <button class="ghost" disabled={!!app.working} onclick={() => bisecting.stop()}>Stop</button>
      </div>
      <p class="small faint">About {left} more to check.</p>
    {/if}
  </div>
{/if}

<style>
  .bisect {
    margin: 8px 0;
    padding: 10px 12px;
    border-radius: 10px;
    border: 1px solid var(--accent-line, var(--accent));
    background: color-mix(in srgb, var(--accent) 12%, transparent);
  }

  .lead {
    margin: 0 0 8px;
  }

  .ways {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }

  .bisect .small {
    margin: 6px 0 0;
  }
</style>
