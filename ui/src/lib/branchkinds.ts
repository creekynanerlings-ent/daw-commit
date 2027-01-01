// Branch kinds: like Git's feat/..., a branch name can start with a kind
// and a "/" ("idea/louder chorus", "mix/warmer", "edit/radio"). The Branches
// tab groups branches by kind.

import type { Branch, ListItem } from './types'

export type Kind = 'idea' | 'milestone' | 'custom'

export const KINDS: { kind: Kind; label: string; hint: string }[] = [
  { kind: 'idea', label: 'Idea', hint: 'Something to try: a different drop, a new bass' },
  { kind: 'milestone', label: 'Milestone', hint: 'Work towards a milestone: mix, master' },
  { kind: 'custom', label: 'Custom…', hint: 'Your own kind, in front of the name: vocals/take 2' },
]

/** A branch's whole name: the kind's part in front (a Custom kind left empty: just the name). */
export function fullName(kind: Kind, milestone: string, name: string, custom = ''): string {
  const n = name.trim()
  if (!n) return ''
  const front = kind === 'idea' ? 'idea' : kind === 'milestone' ? milestone.trim().toLowerCase() : custom.trim().toLowerCase()
  return front ? `${front}/${n}` : n
}

/** In the window the kind comes only from the menu: why a name or a Custom kind can't have a "/" ("" when neither has). */
export const slashIn = (name: string, custom = ''): string =>
  name.includes('/') || custom.includes('/') ? 'Pick the kind from the menu, not with “/”.' : ''

/** The kinds the song's branches use that the menu doesn't already have (Idea, the milestones): to offer again. */
export function usedKinds(branches: Branch[], milestones: ListItem[]): string[] {
  const built = new Set(['', 'idea', ...milestones.map(m => m.name.toLowerCase())])
  return [...new Set(branches.map(b => kindOf(b.name).toLowerCase()))].filter(k => !built.has(k)).sort()
}

/** The kind part of a branch's name ("" for none): all but its last part. */
export const kindOf = (name: string): string => (name.includes('/') ? name.slice(0, name.lastIndexOf('/')) : '')

export interface Group {
  kind: string // "" for branches without a kind
  label: string
  branches: Branch[]
}

/** The branches by kind: those without one (main first), then Ideas, each milestone in the list's order, Edits, then others A–Z. */
export function groups(branches: Branch[], milestones: ListItem[]): Group[] {
  const by = new Map<string, Branch[]>()
  for (const b of branches) {
    const k = kindOf(b.name)
    by.set(k, [...(by.get(k) ?? []), b])
  }
  const order = ['', 'idea', ...milestones.map(m => m.name.toLowerCase()), 'edit']
  const rank = (k: string) => {
    const i = order.indexOf(k.toLowerCase())
    return i < 0 ? order.length : i
  }
  const kinds = [...by.keys()].sort((a, b) => rank(a) - rank(b) || a.toLowerCase().localeCompare(b.toLowerCase()))
  return kinds.map(k => {
    const bs = by.get(k)!
    if (!k) bs.sort((a, b) => Number(b.name === 'main') - Number(a.name === 'main'))
    const label = k === 'idea' ? 'Ideas' : k === 'edit' ? 'Edits'
      : milestones.find(m => m.name.toLowerCase() === k.toLowerCase())?.name ?? k
    return { kind: k, label, branches: bs }
  })
}

/** Why a new branch can't have this name, as in Git: a branch is named like
 * its kind ("idea" and "idea/x" can't both be). "" when it can. */
export function clashWith(name: string, branches: Branch[]): string {
  const low = name.trim().toLowerCase()
  if (!low) return ''
  for (const b of branches) {
    const k = b.name.toLowerCase()
    if (k.startsWith(low + '/'))
      return `There’s a branch “${b.name}”, so “${name.trim()}” is the name of a kind. Pick another name or kind.`
    if (low.startsWith(k + '/'))
      return `There’s already a branch “${b.name}”, so “${name.trim()}” can’t be made. Pick another name or kind.`
  }
  return ''
}
