<script lang="ts">
  // What the control under the pointer (or with the keyboard's focus) does:
  // one line at the window's foot, like Live's Info View (hint.svelte.ts).
  import { hint } from './hint.svelte'
</script>

<!-- (aria-hidden: screen readers get each text as its control's description) -->
<div class="helpline" aria-hidden="true">{hint.text}</div>

<style>
  .helpline {
    position: fixed;
    left: 0;
    right: 0;
    bottom: 0;
    z-index: 60;
    height: var(--helpline-h);
    padding: 4px 12px;
    line-height: 1.35;
    font-size: var(--fs-sm);
    color: var(--muted);
    background: var(--panel);
    border-top: 1px solid var(--line);
    pointer-events: none;
    overflow: hidden;
    display: -webkit-box;
    -webkit-box-orient: vertical;
    -webkit-line-clamp: 2;
    line-clamp: 2;
  }
</style>
