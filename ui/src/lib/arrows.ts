// Arrow keys in a row of choices (tabs, radio buttons): Left/Up and
// Right/Down step, wrapping round, and Home/End go to the ends.

/** The index an arrow key moves to from `at` among `count` items, or null
 * for any other key. */
export function arrowTo(key: string, at: number, count: number): number | null {
  if (!count) return null
  switch (key) {
    case 'ArrowRight':
    case 'ArrowDown':
      return (at + 1) % count
    case 'ArrowLeft':
    case 'ArrowUp':
      return (at - 1 + count) % count
    case 'Home':
      return 0
    case 'End':
      return count - 1
    default:
      return null
  }
}

/** For a keydown in a group: picks and focuses the item an arrow key moves
 * to. `items` are the group's buttons, in order; pick(i) chooses one. */
export function onArrows(e: KeyboardEvent, items: HTMLElement[], pick: (i: number) => void): void {
  const at = items.indexOf(document.activeElement as HTMLElement)
  const to = arrowTo(e.key, at < 0 ? 0 : at, items.length)
  if (to === null) return
  e.preventDefault()
  pick(to)
  items[to].focus()
}
