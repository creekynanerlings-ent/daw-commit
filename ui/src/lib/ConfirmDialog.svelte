<script lang="ts">
  // The app's "are you sure?", asked with app.confirm(). Cancel has the
  // focus, so Enter never throws anything away by accident.
  import Modal from './Modal.svelte'
  import { app } from './state.svelte'
</script>

{#if app.confirming}
  {@const q = app.confirming}
  <Modal label={q.title} onclose={() => q.answer(false)} width={440}>
    <h2>{q.title}</h2>
    <p>{q.text}</p>
    <div class="buttons">
      <button data-autofocus onclick={() => q.answer(false)}>Cancel</button>
      <button class={q.danger ? 'danger' : 'primary'} onclick={() => q.answer(true)}>{q.yes}</button>
    </div>
  </Modal>
{/if}

<style>
  h2 {
    margin: 0 0 8px;
    font-size: var(--fs-lg);
  }

  p {
    margin: 0 0 16px;
    color: var(--muted);
  }

  .buttons {
    display: flex;
    justify-content: flex-end;
    gap: 8px;
  }
</style>
