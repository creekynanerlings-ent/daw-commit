<script lang="ts" module>
  export interface MenuItem {
    label: string
    run: () => void
    hint?: string // what it does, in the help line at the window's foot
    danger?: boolean
    disabled?: boolean
    checked?: boolean // a choice of several (role menuitemradio)
    group?: string // a heading before it (e.g. "Appearance")
  }
</script>

<script lang="ts">
  import { help } from './hint.svelte'

  // A button that opens a short list of actions (WAI-ARIA's menu button):
  // Enter, Space or ↓ opens it on the first item; ↑/↓, Home and End move;
  // Esc or Tab closes it, back on the button; clicking outside closes it.
  let { label, items, text = '⋯', align = 'end' }: {
    label: string // what the button is for, for a screen reader ("More")
    items: MenuItem[]
    text?: string
    align?: 'start' | 'end'
  } = $props()

  let open = $state(false)
  let button: HTMLButtonElement | undefined = $state()
  let menu: HTMLElement | undefined = $state()
  const id = `menu-${Math.random().toString(36).slice(2, 9)}`

  const entries = () => [...(menu?.querySelectorAll<HTMLElement>('[role^=menuitem]:not([disabled])') ?? [])]

  async function show(at: 'first' | 'last' = 'first') {
    open = true
    await new Promise(r => setTimeout(r, 0))
    const all = entries()
    ;(at === 'first' ? all[0] : all[all.length - 1])?.focus()
  }

  function close(focusButton = true) {
    open = false
    if (focusButton) button?.focus()
  }

  function pick(it: MenuItem) {
    close()
    it.run()
  }

  function onButtonKey(e: KeyboardEvent) {
    if (e.key === 'ArrowDown' || e.key === 'Enter' || e.key === ' ') {
      e.preventDefault()
      void show('first')
    } else if (e.key === 'ArrowUp') {
      e.preventDefault()
      void show('last')
    }
  }

  function onMenuKey(e: KeyboardEvent) {
    const all = entries()
    const at = all.indexOf(document.activeElement as HTMLElement)
    let to = -1
    if (e.key === 'ArrowDown') to = (at + 1) % all.length
    else if (e.key === 'ArrowUp') to = (at - 1 + all.length) % all.length
    else if (e.key === 'Home') to = 0
    else if (e.key === 'End') to = all.length - 1
    else if (e.key === 'Escape') {
      e.preventDefault()
      close()
      return
    } else if (e.key === 'Tab') {
      close(false)
      return
    }
    if (to >= 0) {
      e.preventDefault()
      all[to]?.focus()
    }
  }

  $effect(() => {
    if (!open) return
    const outside = (e: PointerEvent) => {
      if (!menu?.contains(e.target as Node) && !button?.contains(e.target as Node)) close(false)
    }
    document.addEventListener('pointerdown', outside)
    return () => document.removeEventListener('pointerdown', outside)
  })
</script>

<span class="menu-wrap">
  <button bind:this={button} class="ghost trigger" aria-haspopup="menu" aria-expanded={open} aria-controls={id}
    aria-label={label} title={label} onclick={() => (open ? close() : show())} onkeydown={onButtonKey}>{text}</button>
  {#if open}
    <div class="menu {align}" role="menu" {id} aria-label={label} bind:this={menu} tabindex="-1" onkeydown={onMenuKey}>
      {#each items as it, i (it.label + i)}
        {#if it.group && it.group !== items[i - 1]?.group}
          {#if i > 0}<div class="sep" role="separator"></div>{/if}
          <div class="group" aria-hidden="true">{it.group}</div>
        {/if}
        <button role={it.checked === undefined ? 'menuitem' : 'menuitemradio'} aria-checked={it.checked}
          class:danger={it.danger} disabled={it.disabled} use:help={it.hint} tabindex="-1" onclick={() => pick(it)}>
          {#if it.checked !== undefined}<span class="mark" aria-hidden="true">{it.checked ? '●' : ''}</span>{/if}
          {it.label}
        </button>
      {/each}
    </div>
  {/if}
</span>

<style>
  .menu-wrap {
    position: relative;
    display: inline-block;
  }

  .trigger {
    min-width: 32px;
    min-height: 28px;
    font-size: var(--fs-lg);
    line-height: 1;
  }

  .menu {
    position: absolute;
    top: calc(100% + 4px);
    z-index: 40;
    min-width: 190px;
    padding: 4px;
    background: var(--panel-2);
    border: 1px solid var(--line-strong);
    border-radius: var(--r);
    box-shadow: var(--shadow);
    display: grid;
  }

  .menu.end {
    right: 0;
  }

  .menu.start {
    left: 0;
  }

  .menu button {
    text-align: left;
    border: none;
    background: transparent;
    padding: 6px 10px;
    border-radius: var(--r-sm);
    min-height: 28px;
    display: flex;
    gap: 8px;
    align-items: center;
    white-space: nowrap;
  }

  .menu button:hover:not(:disabled),
  .menu button:focus-visible {
    background: var(--hover);
    outline: none;
  }

  .mark {
    width: 10px;
    font-size: 8px;
    color: var(--accent);
  }

  .group {
    padding: 4px 10px 2px;
    font-size: var(--fs-xs);
    color: var(--faint);
    text-transform: uppercase;
    letter-spacing: 0.04em;
  }

  .sep {
    height: 1px;
    background: var(--line);
    margin: 4px 2px;
  }
</style>
