<script lang="ts">
  // The History tab's player: the files opened with Listen, one playing at a
  // time. With two open, A/B switches between them at the same point, so a
  // change is heard right where it happens. It plays in the window, never
  // through Live.
  import { help } from './hint.svelte'
  import { listening } from './listen.svelte'

  let players: HTMLAudioElement[] = $state([])
  let playing = $state(false)
  let time = $state(0)
  let length = $state(0)
  let failed = $state<Record<string, boolean>>({})

  let clip = $derived(listening.clips[listening.on])
  const el = () => players[listening.on]

  const clock = (s: number) => {
    if (!Number.isFinite(s)) return '0:00'
    const m = Math.floor(s / 60)
    return `${m}:${String(Math.floor(s % 60)).padStart(2, '0')}`
  }

  function toggle() {
    const a = el()
    if (!a) return
    if (a.paused) void a.play().catch(() => (failed = { ...failed, [clip.key]: true }))
    else a.pause()
  }

  function seek(v: number) {
    const a = el()
    if (a) a.currentTime = v
    time = v
  }

  /** Plays the other one from the same point (A/B). */
  function swap(to: number) {
    if (to === listening.on || !listening.clips[to]) return
    const from = el()
    const was = !!from && !from.paused
    const at = from?.currentTime ?? 0
    from?.pause()
    listening.on = to
    const a = players[to]
    if (!a) return
    a.currentTime = Math.min(at, Number.isFinite(a.duration) ? a.duration : at)
    if (was) void a.play().catch(() => (failed = { ...failed, [listening.clips[to].key]: true }))
  }

  function draw(canvas: HTMLCanvasElement, peaks: number[] | null) {
    const paint = (p: number[] | null) => {
      const g = canvas.getContext?.('2d')
      if (!g || !p) return
      const w = canvas.width, h = canvas.height
      g.clearRect(0, 0, w, h)
      g.fillStyle = getComputedStyle(canvas).color
      const bw = w / p.length
      p.forEach((v, i) => {
        const bh = Math.max(1, v * h)
        g.fillRect(i * bw, (h - bh) / 2, Math.max(1, bw - 1), bh)
      })
    }
    paint(peaks)
    return { update: paint }
  }
</script>

{#if listening.clips.length || listening.loading || listening.error}
  <section class="player" aria-label="Listen">
    {#if listening.error}<p class="small warn">{listening.error}</p>{/if}
    {#if listening.clips.length > 1}
      <div class="ab" role="radiogroup" aria-label="Which one plays">
        {#each listening.clips as c, i (c.key)}
          <button role="radio" aria-checked={listening.on === i} class:on={listening.on === i} onclick={() => swap(i)}
            use:help={'Play this one from the same point'}>{i === 0 ? 'A' : 'B'}: {c.label}</button>
        {/each}
      </div>
    {/if}
    {#each listening.clips as c, i (c.key)}
      <audio bind:this={players[i]} src={c.url} preload="auto"
        onplay={() => { if (i === listening.on) playing = true }} onpause={() => { if (i === listening.on) playing = false }}
        onended={() => { if (i === listening.on) playing = false }}
        ontimeupdate={e => { if (i === listening.on) time = (e.currentTarget as HTMLAudioElement).currentTime }}
        onloadedmetadata={e => { if (i === listening.on) length = (e.currentTarget as HTMLAudioElement).duration }}
        onerror={() => (failed = { ...failed, [c.key]: true })}></audio>
    {/each}
    {#if clip}
      <div class="what small"><span class="faint">{listening.clips.length > 1 ? (listening.on === 0 ? 'A' : 'B') : playing ? 'Playing' : 'Ready to play'}:</span>
        {clip.path.split('/').pop()} <span class="faint">· {clip.label}</span></div>
      {#if failed[clip.key]}
        <p class="small warn" use:help={'Open it in Live, or back up the version and play it from there.'}>Can’t play this file here.</p>
      {:else}
        <div class="controls">
          <button class="primary tiny play" aria-label={playing ? 'Pause' : 'Play'} onclick={toggle}>{playing ? '❚❚' : '▶'}</button>
          <div class="bar">
            {#if clip.peaks}<canvas class="wave" width="480" height="36" aria-hidden="true" use:draw={clip.peaks}></canvas>{/if}
            <input type="range" min="0" max={length || 0} step="0.01" value={time} aria-label="Position"
              aria-valuetext="{clock(time)} of {clock(length)}" oninput={e => seek(+(e.currentTarget as HTMLInputElement).value)} />
          </div>
          <span class="time small faint">{clock(time)} / {clock(length)}</span>
          <button class="ghost tiny" aria-label="Close the player" onclick={() => { el()?.pause(); listening.clear() }}>×</button>
        </div>
      {/if}
    {:else if listening.loading}
      <p class="small faint">Opening…</p>
    {/if}
  </section>
{/if}

<style>
  .player {
    margin: 8px 0 10px;
    padding: 8px 10px;
    border: 1px solid var(--line);
    border-radius: 10px;
    background: var(--panel-2);
  }

  .ab {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
    margin-bottom: 6px;
  }

  .ab button.on {
    border-color: var(--accent);
    background: color-mix(in srgb, var(--accent) 18%, transparent);
  }

  .controls {
    display: flex;
    align-items: center;
    gap: 8px;
    margin-top: 4px;
  }

  .play {
    min-width: 34px;
  }

  .bar {
    position: relative;
    flex: 1;
    min-width: 80px;
  }

  .wave {
    position: absolute;
    inset: 0;
    width: 100%;
    height: 100%;
    color: color-mix(in srgb, var(--accent) 55%, transparent);
    pointer-events: none;
  }

  .bar input {
    position: relative;
    width: 100%;
    height: 36px;
    margin: 0;
    background: transparent;
  }

  .time {
    white-space: nowrap;
    font-variant-numeric: tabular-nums;
  }

  .what {
    overflow-wrap: anywhere;
  }
</style>
