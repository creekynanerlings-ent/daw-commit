// Branch kinds: like Git's feat/..., a branch name can start with a kind
// and a "/" ("idea/louder chorus", "mix/warmer", "edit/radio"). The Branches
// tab groups branches by kind.

import type { Branch, ListItem } from './types'

/** A branch's whole name: its group, a "/", then the name (no group: just the name).
 * A group the song's branches already use keeps the case it has there. */
export function fullName(group: string, name: string, branches: Branch[] = []): string {
  const n = name.trim()
  if (!n) return ''
  const g = group.trim()
  if (!g) return n
  const same = branches.map(b => kindOf(b.name)).find(k => k && k.toLowerCase() === g.toLowerCase())
  return `${same ?? g.toLowerCase()}/${n}`
}

const LAST = 'dcm.branch-group'

/** The group the last new branch had ("idea" at first, "" if that one had none): a new branch starts with it. */
export function lastGroup(): string {
  try { return localStorage.getItem(LAST) ?? 'idea' } catch { return 'idea' }
}

/** Remembers a new branch's group for the next one. */
export function rememberGroup(group: string): void {
  try { localStorage.setItem(LAST, group.trim()) } catch { /* (no storage: it starts as idea) */ }
}

/** In the window a branch's group and name each have a box: why one can't have a "/" ("" when neither has). */
export const slashIn = (name: string, group = ''): string =>
  name.includes('/') || group.includes('/') ? 'Use the two boxes: no “/” in either.' : ''

/** The groups to suggest: idea, then the ones the song's branches use, A–Z. */
export function usedGroups(branches: Branch[]): string[] {
  const seen = new Map<string, string>()
  for (const b of branches) {
    const k = kindOf(b.name)
    if (k && !seen.has(k.toLowerCase())) seen.set(k.toLowerCase(), k)
  }
  seen.delete('idea')
  return ['idea', ...[...seen.values()].sort((a, b) => a.toLowerCase().localeCompare(b.toLowerCase()))]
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
      return `There’s a branch “${b.name}”, so “${name.trim()}” is the name of a group. Pick another name or group.`
    if (low.startsWith(k + '/'))
      return `There’s already a branch “${b.name}”, so “${name.trim()}” can’t be made. Pick another name or group.`
  }
  return ''
}
