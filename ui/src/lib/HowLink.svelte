<script lang="ts">
  // "How?": the guide's section on it, in the browser, where the how-to lives
  // so the window doesn't have to say it.
  import { api } from './api'

  let { section, label = 'How?' }: { section: string; label?: string } = $props()
</script>

<button type="button" class="how" onclick={() => void api.openLink('guide', section).catch(() => {})}
  aria-label="{label} (opens the user guide)">{label}</button>

<style>
  .how {
    background: none;
    border: 0;
    padding: 0 2px;
    color: var(--accent);
    text-decoration: underline;
    cursor: pointer;
    font: inherit;
  }
</style>
