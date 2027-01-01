<script lang="ts">
  // Messages in the corner. Errors are read out at once (role="alert") and
  // stay until dismissed; the others are read out politely and go on their
  // own, but not while the pointer or focus is on them.
  import { app } from './state.svelte'

  let errors = $derived(app.toasts.filter(t => t.kind === 'error'))
  let others = $derived(app.toasts.filter(t => t.kind !== 'error'))
</script>

{#snippet toast(t: (typeof app.toasts)[number])}
  <div class="toast {t.kind}">
    <span class="kind">{t.kind === 'error' ? 'Error' : t.kind === 'ok' ? 'Done' : 'Note'}:</span>
    <div class="body">
      <div>{t.text}</div>
      {#if t.hint}<div class="hint">{t.hint}</div>{/if}
    </div>
    {#if t.action}
      {@const a = t.action}
      <button class="undo" onclick={() => { app.dismiss(t.id); a.run() }}>{a.label}</button>
    {/if}
    <button class="ghost" aria-label="Dismiss" onclick={() => app.dismiss(t.id)}>×</button>
  </div>
{/snippet}

<div class="toasts" role="presentation"
  onmouseenter={() => (app.toastsHeld = true)} onmouseleave={() => (app.toastsHeld = false)}
  onfocusin={() => (app.toastsHeld = true)} onfocusout={() => (app.toastsHeld = false)}>
  <div role="alert">
    {#each errors as t (t.id)}{@render toast(t)}{/each}
  </div>
  <div role="status" aria-live="polite">
    {#each others as t (t.id)}{@render toast(t)}{/each}
  </div>
</div>

<style>
  .toasts {
    position: fixed;
    right: 14px;
    bottom: calc(var(--helpline-h) + 10px); /* (above the help line) */
    z-index: 50;
    max-width: min(420px, calc(100vw - 28px));
  }

  .toasts > div {
    display: grid;
    gap: 8px;
  }

  .toasts > div:not(:empty) + div:not(:empty) {
    margin-top: 8px;
  }

  .toast {
    display: flex;
    gap: 10px;
    align-items: flex-start;
    padding: 10px 10px 10px 14px;
    border-radius: var(--r);
    background: var(--panel-2);
    border: 1px solid var(--line);
    box-shadow: var(--shadow);
    white-space: pre-line;
  }

  .toast.ok { border-left: 3px solid var(--ok); }
  .toast.error { border-left: 3px solid var(--danger); }
  .toast.info { border-left: 3px solid var(--accent); }

  /* The kind in words too, not only the stripe's colour: shown for errors,
     for screen readers only for the others. */
  .kind {
    font-weight: 600;
    color: var(--danger);
  }

  .toast:not(.error) .kind {
    position: absolute;
    width: 1px;
    height: 1px;
    overflow: hidden;
    clip: rect(0 0 0 0);
  }

  .body {
    flex: 1;
  }

  .hint {
    margin-top: 4px;
    color: var(--muted);
    font-size: var(--fs-sm);
  }

  .toast button.undo {
    padding: 2px 10px;
    font-size: var(--fs-sm);
    font-weight: 600;
    line-height: 1.5;
  }

  .toast button:not(.undo) {
    padding: 0 6px;
    font-size: var(--fs-lg);
    line-height: 1;
  }
</style>
