// Keyboard use of a dialog (WAI-ARIA's dialog pattern): focus goes into it
// when it opens, Tab and Shift+Tab stay inside it, Esc closes it, and focus
// goes back to what had it when it closes.

const FOCUSABLE =
  'a[href], button:not([disabled]), input:not([disabled]), textarea:not([disabled]), select:not([disabled]), [tabindex]:not([tabindex="-1"])'

/** The controls in `node` that Tab can reach, in order. */
export function focusables(node: HTMLElement): HTMLElement[] {
  return [...node.querySelectorAll<HTMLElement>(FOCUSABLE)].filter(e => !e.hidden && e.getAttribute('aria-hidden') !== 'true')
}

export interface DialogOptions {
  /** Esc: close the dialog (left out: Esc does nothing, e.g. while it's busy). */
  onescape?: () => void
}

/** A Svelte action for a dialog's element: use:dialog={{ onescape }}. */
export function dialog(node: HTMLElement, options: DialogOptions = {}) {
  let opts = options
  const before = document.activeElement as HTMLElement | null

  // Into the dialog: the field or button marked data-autofocus, else its
  // first control, else the dialog itself.
  queueMicrotask(() => {
    if (node.contains(document.activeElement)) return
    const first = node.querySelector<HTMLElement>('[data-autofocus]') ?? focusables(node)[0]
    if (first) first.focus()
    else {
      node.tabIndex = -1
      node.focus()
    }
  })

  function onkeydown(e: KeyboardEvent) {
    if (e.key === 'Escape') {
      if (opts.onescape) {
        e.preventDefault()
        e.stopPropagation()
        opts.onescape()
      }
      return
    }
    if (e.key !== 'Tab') return
    const all = focusables(node)
    if (!all.length) {
      e.preventDefault()
      return
    }
    const first = all[0], last = all[all.length - 1]
    const at = document.activeElement
    if (e.shiftKey && (at === first || !node.contains(at))) {
      e.preventDefault()
      last.focus()
    } else if (!e.shiftKey && (at === last || !node.contains(at))) {
      e.preventDefault()
      first.focus()
    }
  }

  node.addEventListener('keydown', onkeydown)
  return {
    update(next: DialogOptions = {}) {
      opts = next
    },
    destroy() {
      node.removeEventListener('keydown', onkeydown)
      // Back where it was, if that's still on the page.
      if (before && before.isConnected && typeof before.focus === 'function') before.focus()
    },
  }
}
