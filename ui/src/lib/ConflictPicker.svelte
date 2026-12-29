<script lang="ts">
  // What both sides changed differently, grouped by track: one row per
  // setting with each side's value, a button per side to pick it. Shared by
  // merging (a branch each side) and undoing a version (current vs back).
  import { onArrows } from './arrows'
  import { plainChange } from './format'

  // 'AudioTrack "Bass"' as Live says it: "Bass (audio track)".
  const unitName = (u: string) =>
    /^(MidiTrack|AudioTrack|GroupTrack|ReturnTrack) "(.*)"$/.test(u) ? plainChange(`~ ${u} (id 0)`) : u
  import type { Choice, Conflict } from './types'

  let {
    conflicts,
    choices = $bindable(),
    ours,
    theirs,
  }: {
    conflicts: Conflict[]
    choices: Record<string, Choice>
    ours: string // what a side is called: a branch, "Current"
    theirs: string
  } = $props()

  // Tracks (and files) in the order they come, with their conflicts.
  let groups = $derived.by(() => {
    const out: { unit: string; file: string; items: Conflict[] }[] = []
    for (const c of conflicts) {
      const g = out.find(g => g.unit === c.unit && g.file === c.file)
      if (g) g.items.push(c)
      else out.push({ unit: c.unit, file: c.file, items: [c] })
    }
    return out
  })

  function all(side: Choice) {
    for (const c of conflicts) choices[c.key] = side
  }

  function sides(c: Conflict): { choice: Choice; label: string; value: string }[] {
    const out: { choice: Choice; label: string; value: string }[] = [
      { choice: 'ours', label: ours, value: c.ours_value ?? '' },
      { choice: 'theirs', label: theirs, value: c.theirs_value ?? '' },
    ]
    if (c.can_keep_both) out.push({ choice: 'both', label: 'Keep both', value: 'two copies' })
    return out
  }
</script>

<div class="picker">
  <div class="all">
    <span class="muted small">Take everything from</span>
    <button onclick={() => all('ours')}>{ours}</button>
    <button onclick={() => all('theirs')}>{theirs}</button>
  </div>
  {#each groups as g (g.file + g.unit)}
    <div class="group">
      <div class="unit">
        <b>{unitName(g.unit)}</b>
        {#if g.file !== g.unit}<span class="faint small">{g.file}</span>{/if}
      </div>
      {#each g.items as c (c.key)}
        {@const options = sides(c)}
        <div class="row">
          <div class="what small">{c.setting || c.description}</div>
          <!-- Radio buttons (WAI-ARIA's pattern): Tab reaches the chosen one
               (or the first), arrow keys move the choice. -->
          <div class="choices" role="radiogroup" aria-label={`${unitName(g.unit)}: ${c.setting || c.description}`}>
            {#each options as s, i (s.choice)}
              {@const picked = choices[c.key] === s.choice}
              <button class="side" class:picked role="radio" aria-checked={picked}
                tabindex={picked || (i === 0 && !options.some(o => o.choice === choices[c.key])) ? 0 : -1}
                onclick={() => (choices[c.key] = s.choice)}
                onkeydown={e => onArrows(e, [...(e.currentTarget.parentElement as HTMLElement).querySelectorAll<HTMLElement>('[role=radio]')],
                  j => (choices[c.key] = options[j].choice))}>
                <span class="label">{s.label}</span>
                {#if s.value}<span class="value mono">{s.value}</span>{/if}
              </button>
            {/each}
          </div>
        </div>
      {/each}
    </div>
  {/each}
</div>

<style>
  .picker {
    display: grid;
    gap: 8px;
  }

  .all {
    display: flex;
    gap: 6px;
    align-items: center;
    flex-wrap: wrap;
  }

  .group {
    border: 1px solid var(--line-soft);
    border-radius: var(--r);
    padding: 8px 10px;
  }

  .unit {
    display: flex;
    gap: 8px;
    align-items: baseline;
    margin-bottom: 4px;
  }

  .row {
    display: flex;
    justify-content: space-between;
    align-items: center;
    gap: 12px;
    padding: 6px 0;
  }

  .row + .row {
    border-top: 1px solid var(--line-soft);
  }

  .what {
    min-width: 0;
    overflow-wrap: anywhere;
  }

  .choices {
    display: flex;
    gap: 4px;
    flex: none;
  }

  .side {
    display: grid;
    justify-items: start;
    gap: 1px;
    min-width: 96px;
    text-align: left;
  }

  .side .label {
    font-size: var(--fs-xs);
    color: var(--muted);
  }

  .side.picked {
    background: var(--accent-soft);
    border-color: var(--accent);
    color: var(--accent-text);
  }

  .side.picked .label {
    color: var(--accent-text);
  }

  .value {
    font-size: var(--fs-sm);
  }

  .small {
    font-size: var(--fs-sm);
  }
</style>
