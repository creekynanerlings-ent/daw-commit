<script lang="ts">
  // Which button to choose in Live's "Save changes before closing?" prompt
  // during a hand-off: a small copy of Live's prompt with that button marked.
  import { help } from './hint.svelte'
  import { saveAdvice } from './state.svelte'

  let { action, set, compact = false }: { action: string; set: string; compact?: boolean } = $props()

  let advice = $derived(saveAdvice(action))
  let label = $derived(advice.pick === 'save' ? 'Save' : 'Don’t Save')
</script>

<div class="advice" class:compact>
  <p class="lead" use:help={`${advice.why} Live asks even if you changed nothing; the answer is the same. Cancel in Live stops here, and nothing changes.`}>
    When Live asks to save “{set}”, choose <b>{label}</b>.
  </p>
  <div class="live" aria-hidden="true">
    <span class="in-live">In Live:</span>
    <span class="btn" class:pick={advice.pick === 'dont'}>Don’t Save</span>
    <span class="gap"></span>
    <span class="btn">Cancel</span>
    <span class="btn" class:pick={advice.pick === 'save'}>Save</span>
  </div>
</div>

<style>
  .advice {
    border: 1px solid var(--info-line);
    background: var(--info-bg);
    border-radius: var(--r);
    padding: 10px 12px;
    margin: 0 0 10px;
  }

  .lead {
    margin: 0 0 8px;
  }


  .live {
    display: flex;
    gap: 6px;
    align-items: center;
    margin: 0 0 8px;
    padding: 6px 8px;
    border: 1px dashed var(--line);
    border-radius: var(--r);
    cursor: default;
    user-select: none;
  }

  .in-live {
    font-size: var(--fs-sm);
    color: var(--muted);
  }

  .gap {
    flex: 1;
  }

  .btn {
    pointer-events: none;
    font-size: var(--fs-sm);
    padding: 2px 12px;
    border-radius: 999px;
    border: 1px solid var(--line);
    color: var(--muted);
    white-space: nowrap;
  }

  .btn.pick {
    color: var(--text);
    border-color: var(--accent);
    background: var(--accent-soft);
    font-weight: 600;
    box-shadow: 0 0 0 2px var(--accent-line);
  }

  .btn.pick::after {
    content: ' ← choose this';
    font-weight: 400;
  }



  .compact .lead {
    margin-bottom: 6px;
  }
</style>
