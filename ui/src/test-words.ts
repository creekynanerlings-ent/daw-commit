// The window's word budget (CLAUDE.md, "User-facing text"): checked on what
// every window test renders, just before the test cleans up. Only what shows
// counts: not the help line's texts (aria-description), a closed <details>
// (but its summary), screen-reader-only text, or aria-hidden pictures. A
// dialog's total leaves out lists (data you asked to see, like files or
// tracks) and an opened fold (`.advanced`, or an open <details>).

export const LINE = 15 // words in one paragraph, heading, banner or message
export const DIALOG = 40 // words in a whole dialog, before anything is opened

function visible(el: Element, skip = ''): string {
  let out = ''
  for (const n of el.childNodes) {
    if (n.nodeType === 3) out += ' ' + n.textContent
    else if (n instanceof Element) {
      if (n.matches('.sr, [aria-hidden="true"], script, style, option, textarea, select, pre, code')) continue
      if (skip && n.matches(skip)) continue
      if (n.closest('details:not([open])') && !n.closest('summary') && n.closest('details') !== el.closest('details')) {
        if (!n.matches('summary')) continue
      }
      out += ' ' + visible(n, skip)
    }
  }
  return out
}

export const words = (t: string) => t.split(/\s+/).filter(w => /[A-Za-z]/.test(w)).length

export function overBudget(root: ParentNode = document.body): string[] {
  const bad: string[] = []
  for (const el of root.querySelectorAll('p, h1, h2, h3, h4, summary, legend, .banner')) {
    if (el.closest('details:not([open])') && !el.closest('summary')) continue
    const t = visible(el).replace(/\s+/g, ' ').trim()
    if (words(t) > LINE) bad.push(`${words(t)} words in a line: “${t}”`)
  }
  for (const d of root.querySelectorAll('[role="dialog"], [role="alertdialog"]')) {
    const t = visible(d, 'ul, ol, table, .advanced, details[open] > :not(summary)').replace(/\s+/g, ' ').trim()
    if (words(t) > DIALOG) bad.push(`${words(t)} words in a dialog: “${t.slice(0, 400)}”`)
  }
  return bad
}
