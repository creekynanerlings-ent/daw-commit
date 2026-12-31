<script lang="ts">
  // Starts Find when it broke: pick a version where it sounded right, and
  // one where it's wrong (the latest, unless you pick another).
  import Modal from './Modal.svelte'
  import { bisecting } from './bisect.svelte'
  import { dateTime, title } from './format'
  import { app } from './state.svelte'

  let { onclose }: { onclose: () => void } = $props()

  let vs = $derived(app.versions)
  let wrong = $state(app.versions[0]?.id ?? '')
  let fine = $state(app.versions[app.versions.length - 1]?.id ?? '')
  const name = (id: string) => { const v = vs.find(x => x.id === id); return v ? `${title(v.message) || '(no title)'} · ${dateTime(v.time)}` : '' }
  let between = $derived(Math.max(0, vs.findIndex(v => v.id === fine) - vs.findIndex(v => v.id === wrong) - 1))
  let ok = $derived(vs.findIndex(v => v.id === wrong) < vs.findIndex(v => v.id === fine))

  async function go(e: Event) {
    e.preventDefault()
    const f = vs.find(v => v.id === fine), w = vs.find(v => v.id === wrong)
    if (!f || !w || !ok) return
    onclose()
    await bisecting.start(f, w)
  }
</script>

<Modal label="Find when it broke" {onclose} width={560}>
  <h2>Find when it broke</h2>
  <p class="muted small">Something sounds wrong now that sounded right before: a click, a muddy bass, a part gone. DAW
    Commit goes to versions in between, and you say whether each one is fine, until the version that broke it is
    found. Each check goes to a version, so Live reopens the song if it's open.</p>
  <form onsubmit={go}>
    <label>Where it sounded right
      <select bind:value={fine}>
        {#each vs as v (v.id)}<option value={v.id}>{name(v.id)}</option>{/each}
      </select>
    </label>
    <label>Where it's wrong
      <select bind:value={wrong}>
        {#each vs as v (v.id)}<option value={v.id}>{name(v.id)}</option>{/each}
      </select>
    </label>
    {#if !ok}
      <p class="small warn">Pick an older version for where it sounded right.</p>
    {:else}
      <p class="small faint">{between} version{between === 1 ? '' : 's'} in between: about
        {Math.ceil(Math.log2(between + 1))} to check.</p>
    {/if}
    <div class="buttons">
      <button type="button" class="ghost" onclick={onclose}>Cancel</button>
      <button type="submit" class="primary" disabled={!ok || !!app.working}>Start</button>
    </div>
  </form>
</Modal>

<style>
  form {
    display: grid;
    gap: 10px;
  }

  label {
    display: grid;
    gap: 4px;
  }

  .buttons {
    display: flex;
    justify-content: flex-end;
    gap: 8px;
  }
</style>
