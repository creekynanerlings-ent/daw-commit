// The help line at the window's foot (HelpLine.svelte), like Live's Info
// View: hover or focus a control and what it does shows there, so the window
// itself needn't explain. `use:help={'…'}` on any element; screen readers get
// the same text as the element's description.

export const hint = $state({ text: '' })

export function help(node: HTMLElement, text: string | null | undefined) {
  let t = text ?? ''
  const show = () => (hint.text = t)
  // Focus shows it only when the keyboard moved there (:focus-visible, as
  // browsers decide for focus rings): a click focuses a tab too, and its
  // text would stay after the pointer left.
  const keyboard = (e: FocusEvent) => {
    let by = true
    try { by = (e.target as Element).matches(':focus-visible') } catch { /* (an older engine: show it) */ }
    if (by) show()
  }
  const hide = () => { if (hint.text === t) hint.text = '' }
  const describe = () => { if (t) node.setAttribute('aria-description', t); else node.removeAttribute('aria-description') }
  describe()
  node.addEventListener('pointerenter', show)
  node.addEventListener('pointerleave', hide)
  node.addEventListener('focusin', keyboard)
  node.addEventListener('focusout', hide)
  return {
    update(next: string | null | undefined) {
      if (hint.text === t) hint.text = next ?? ''
      t = next ?? ''
      describe()
    },
    destroy() {
      hide()
      node.removeEventListener('pointerenter', show)
      node.removeEventListener('pointerleave', hide)
      node.removeEventListener('focusin', keyboard)
      node.removeEventListener('focusout', hide)
    },
  }
}
