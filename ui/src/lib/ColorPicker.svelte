<script lang="ts">
  // A colour picker of the window's own (the system's colour panel isn't
  // there in every plug-in window): a colour wheel (the hue around it, the
  // strength towards the edge), a lightness slider, a colour code, and quick
  // picks. From the keyboard: on the wheel, ←/→ turn the hue and ↑/↓ change
  // the strength (Shift: bigger steps). It shows how the colour will look in
  // the dark and the light window; Done keeps it, Esc or Cancel doesn't.
  import { untrack } from 'svelte'
  import { SWATCHES, colorName, hexToHsl, hslToHex, ink, parseHex } from './colors'

  let { value, label, onpick, onclose }: {
    value: string; label: string; onpick: (hex: string) => void; onclose: () => void
  } = $props()

  // (it starts from the colour given; the picker is made anew each time it opens)
  const start = hexToHsl(untrack(() => value))
  let h = $state(start.h)
  let s = $state(start.s)
  let l = $state(Math.min(90, Math.max(10, start.l)))
  let code = $state('')
  let hex = $derived(hslToHex({ h, s, l }))
  let wheel: HTMLDivElement
  let dragging = false

  $effect(() => {
    code = hex
  })
  $effect(() => {
    wheel.focus() // (opened from the keyboard: you're on the wheel)
  })

  function set(c: string): void {
    if (!parseHex(c)) return
    const x = hexToHsl(c)
    if (x.s > 0.5) h = x.h
    s = x.s
    l = Math.min(90, Math.max(10, x.l))
  }

  function fromPointer(e: PointerEvent): void {
    const r = wheel.getBoundingClientRect()
    const dx = e.clientX - (r.left + r.width / 2)
    const dy = e.clientY - (r.top + r.height / 2)
    h = ((Math.atan2(dy, dx) * 180) / Math.PI + 90 + 360) % 360
    s = Math.min(100, (Math.hypot(dx, dy) / (r.width / 2)) * 100)
  }

  function keys(e: KeyboardEvent): void {
    const step = e.shiftKey ? 15 : 5
    if (e.key === 'ArrowRight') h = (h + step) % 360
    else if (e.key === 'ArrowLeft') h = (h - step + 360) % 360
    else if (e.key === 'ArrowUp') s = Math.min(100, s + step)
    else if (e.key === 'ArrowDown') s = Math.max(0, s - step)
    else return
    e.preventDefault()
  }

  // Where the marker is: the hue as an angle (0 at the top), the strength as the distance.
  let mx = $derived(50 + (s / 2) * Math.sin((h * Math.PI) / 180))
  let my = $derived(50 - (s / 2) * Math.cos((h * Math.PI) / 180))
  let stops = $derived([0, 60, 120, 180, 240, 300, 360].map(d => `hsl(${d} 100% ${l}%)`).join(', '))
</script>

<!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
<div class="picker" role="group" aria-label={label}
  onkeydown={e => { if (e.key === 'Escape') { e.stopPropagation(); onclose() } }}>
  <div class="top">
    <div class="wheel" bind:this={wheel} role="slider" tabindex="0" aria-label="Colour wheel: ←/→ the colour, ↑/↓ how strong"
      aria-valuemin={0} aria-valuemax={360} aria-valuenow={Math.round(h)}
      aria-valuetext="{colorName(hex)}, strength {Math.round(s)}%"
      style:background="radial-gradient(circle closest-side, hsl(0 0% {l}%), transparent), conic-gradient({stops})"
      onkeydown={keys}
      onpointerdown={e => { dragging = true; wheel.setPointerCapture?.(e.pointerId); fromPointer(e) }}
      onpointermove={e => dragging && fromPointer(e)}
      onpointerup={() => (dragging = false)}>
      <span class="mark" style:left="{mx}%" style:top="{my}%" style:background={hex}></span>
    </div>
    <div class="side">
      <label class="small">Lightness
        <input type="range" min="10" max="90" bind:value={l} aria-valuetext="{Math.round(l)}%" />
      </label>
      <label class="small">Colour code
        <input class="code" maxlength="7" spellcheck="false" bind:value={code}
          onchange={() => set(code)} onkeydown={e => { if (e.key === 'Enter') { e.preventDefault(); set(code) } }} />
      </label>
      <div class="preview" aria-label="How it looks">
        <span class="win dark"><span class="chip" style:--c={ink(hex, true)}>Dark window</span></span>
        <span class="win light"><span class="chip" style:--c={ink(hex, false)}>Light window</span></span>
      </div>
    </div>
  </div>
  <div class="swatches" role="group" aria-label="Quick colours">
    {#each SWATCHES as c}
      <button class="swatch" style:background={c} aria-label={colorName(c)} title={colorName(c)}
        aria-pressed={c === hex} onclick={() => set(c)}></button>
    {/each}
  </div>
  <div class="buttons">
    <button class="ghost" onclick={onclose}>Cancel</button>
    <button class="primary" onclick={() => onpick(hex)}>Done</button>
  </div>
</div>

<style>
  .picker {
    display: grid;
    gap: 12px;
    padding: 12px;
    background: var(--panel-2);
    border: 1px solid var(--line);
    border-radius: var(--r-lg);
  }

  .top {
    display: flex;
    gap: 16px;
    flex-wrap: wrap;
  }

  .wheel {
    position: relative;
    width: 132px;
    height: 132px;
    border-radius: 50%;
    flex: none;
    touch-action: none;
    cursor: crosshair;
  }

  .wheel:focus-visible {
    outline: 2px solid var(--accent);
    outline-offset: 3px;
  }

  .mark {
    position: absolute;
    width: 16px;
    height: 16px;
    margin: -8px 0 0 -8px;
    border-radius: 50%;
    border: 2px solid #fff;
    box-shadow: 0 0 0 1px #000;
    pointer-events: none;
  }

  .side {
    display: grid;
    gap: 8px;
    align-content: start;
    min-width: 160px;
    flex: 1;
  }

  .side label {
    display: grid;
    gap: 4px;
    color: var(--muted);
  }

  .code {
    font-family: var(--mono);
    width: 12ch;
  }

  .preview {
    display: flex;
    gap: 8px;
    flex-wrap: wrap;
  }

  .win {
    padding: 6px 8px;
    border-radius: var(--r);
  }

  .win.dark {
    background: #161021;
  }

  .win.light {
    background: #ffffff;
    border: 1px solid #e3dbef;
  }

  .chip {
    border-radius: 999px;
    padding: 2px 8px;
    font-size: var(--fs-xs);
    border: 1px solid var(--c);
    color: var(--c);
    background: color-mix(in srgb, var(--c) 14%, transparent);
  }

  .swatches {
    display: flex;
    gap: 6px;
    flex-wrap: wrap;
  }

  .swatch {
    width: 24px;
    height: 24px;
    min-height: 24px;
    padding: 0;
    border-radius: 50%;
    border: 2px solid transparent;
  }

  .swatch[aria-pressed='true'] {
    border-color: var(--text);
  }

  .buttons {
    display: flex;
    justify-content: flex-end;
    gap: 8px;
  }
</style>
