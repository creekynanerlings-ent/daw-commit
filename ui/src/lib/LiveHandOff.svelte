<script lang="ts">
  // In the plug-in, an action that rewrites the project's files while Live has
  // its set open: ask first (Live will close the set and open it again), then
  // show the hand-off until the set closes (the plug-in's window goes with it).
  import HowLink from './HowLink.svelte'
  import SaveAdvice from './SaveAdvice.svelte'
  import { dialog } from './dialog'
  import { help } from './hint.svelte'
  import { app } from './state.svelte'

  const steps: Record<string, string> = {
    closing: 'Waiting for Live…',
    working: 'Changing the files…',
    reopening: 'Opening the song again…',
  }
</script>

{#if app.asking}
  <div class="scrim" role="presentation">
    <div class="dialog" role="dialog" aria-modal="true" aria-labelledby="handoff-title"
      use:dialog={{ onescape: () => app.asking?.answer(false) }}>
      <h2 id="handoff-title">{app.asking.what}</h2>
      <p use:help={'Live would save over the files DAW Commit changes, so it closes the song, DAW Commit does this, and Live opens it again. Playback stops.'}>
        Live closes “{app.asking.set}” for a moment.</p>
      {#if app.asking.ahead?.window_gone}
        <p class="warn" use:help={'That version was saved before DAW Commit was on a track. Add DAW Commit to any track (Plug-Ins › Creeky Nanerlings Productions) and choose this song: it carries on where you left off.'}>
          <b>This window closes with the song.</b> Add DAW Commit to a track to come back.
          <HowLink section="answer-live-when-it-closes-your-song" /></p>
      {/if}
      {#if app.asking.ahead?.older}
        <p class="warn" use:help={`Saved by ${app.asking.ahead.saved_with.replace(/^Ableton /, '')}, older than your Live ${app.asking.ahead.live}: Live won't save over it.`}>
          <b>Live may offer Save As…</b> Changed nothing? Choose Don't Save.
          <HowLink section="answer-live-when-it-closes-your-song" /></p>
      {/if}
      <SaveAdvice action={app.asking.action} set={app.asking.set} />
      <div class="buttons">
        <button class="ghost" onclick={() => app.asking?.answer(false)}>Cancel</button>
        <button class="primary" data-autofocus onclick={() => app.asking?.answer(true)}>Continue</button>
      </div>
    </div>
  </div>
{/if}

{#if app.handoff}
  <div class="banner handoff" role="status">
    <div class="row">
      <span>{steps[app.handoff.state] ?? 'Working…'}</span>
      {#if app.handoff.state === 'closing'}
        <button class="ghost" onclick={() => app.stopHandOff()}
          use:help={"Stops waiting. Use it if Live's question is gone and this bar stays."}>Stop</button>
      {/if}
    </div>
    {#if app.handoff.state === 'closing'}
      <SaveAdvice compact action={app.handoff.action} set={(app.handoff.set || 'the set').replace(/\.als$/i, '')} />
    {/if}
  </div>
{/if}

<style>
  .scrim {
    position: fixed;
    inset: 0;
    background: rgb(0 0 0 / 0.5);
    display: grid;
    place-items: center;
    z-index: 40;
  }

  .dialog {
    background: var(--panel);
    border: 1px solid var(--line);
    border-radius: var(--r);
    padding: 18px 20px;
    max-width: 460px;
    box-shadow: var(--shadow);
  }

  h2 {
    font-size: var(--fs-lg);
    margin: 0 0 10px;
  }

  p {
    margin: 0 0 10px;
  }

  .warn {
    border: 1px solid var(--warn-line, var(--line));
    background: var(--warn-bg, transparent);
    border-radius: var(--r);
    padding: 8px 10px;
  }

  .buttons {
    display: flex;
    justify-content: flex-end;
    gap: 8px;
    margin-top: 14px;
  }

  .banner.handoff {
    display: flex;
    flex-direction: column;
    gap: 8px;
    padding: 9px 12px;
    border-radius: var(--r);
    margin-bottom: 12px;
    background: var(--info-bg);
    border: 1px solid var(--info-line);
  }

  .banner.handoff .row {
    display: flex;
    align-items: center;
    gap: 10px;
  }

  .banner.handoff button {
    margin-left: auto;
  }

  .banner.handoff :global(.advice) {
    margin: 0;
    background: var(--panel);
  }
</style>
