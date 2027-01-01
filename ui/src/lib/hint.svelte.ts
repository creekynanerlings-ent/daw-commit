// The help line at the window's foot (HelpLine.svelte), like Live's Info
// View: hover or focus a control and what it does shows there, so the window
// itself needn't explain. `use:help={'…'}` on any element; screen readers get
// the same text as the element's description.
//
// Keyboard users reach it too: an element that can't take focus (a line of
// text, a heading) is put in the Tab order while it has help, and a disabled
// control (which gets no pointer or focus events) shows its help as a
// tooltip instead.

export const hint = $state({ text: '' })

const FOCUSABLE = 'a[href], button, input, select, textarea, summary, [tabindex], [contenteditable="true"]'

export function help(node: HTMLElement, text: string | null | undefined) {
  let t = text ?? ''
  let shown = false // this element's text is the one in the help line
  const show = () => {
    if (!t) return
    hint.text = t
    shown = true
  }
  // Focus shows it only when the keyboard moved there (:focus-visible, as
  // browsers decide for focus rings): a click focuses a tab too, and its
  // text would stay after the pointer left.
  const keyboard = (e: FocusEvent) => {
    let by = true
    try { by = (e.target as Element).matches(':focus-visible') } catch { /* (an older engine: show it) */ }
    if (by) show()
  }
  const hide = () => {
    if (shown && hint.text === t) hint.text = ''
    shown = false
  }
  // (not one screen readers skip: its words are said by the control it belongs to)
  const madeFocusable = !node.matches(FOCUSABLE) && !node.closest('[aria-hidden="true"]')
  const disabled = () => (node as HTMLButtonElement).disabled === true
  const describe = () => {
    if (t) node.setAttribute('aria-description', t)
    else node.removeAttribute('aria-description')
    if (madeFocusable) {
      if (t) node.setAttribute('tabindex', '0')
      else node.removeAttribute('tabindex')
    }
    // (a disabled control gets no events: its help, often why it's off, as a tooltip)
    if (t && disabled()) node.setAttribute('title', t)
    else if (node.hasAttribute('title') && !disabled()) node.removeAttribute('title')
  }
  describe()
  const watch = new MutationObserver(describe)
  watch.observe(node, { attributes: true, attributeFilter: ['disabled'] })
  node.addEventListener('pointerenter', show)
  node.addEventListener('pointerleave', hide)
  node.addEventListener('focusin', keyboard)
  node.addEventListener('focusout', hide)
  return {
    update(next: string | null | undefined) {
      const was = t
      t = next ?? ''
      if (shown && hint.text === was) {
        hint.text = t
        if (!t) shown = false
      }
      describe()
    },
    destroy() {
      hide()
      watch.disconnect()
      node.removeEventListener('pointerenter', show)
      node.removeEventListener('pointerleave', hide)
      node.removeEventListener('focusin', keyboard)
      node.removeEventListener('focusout', hide)
    },
  }
}
