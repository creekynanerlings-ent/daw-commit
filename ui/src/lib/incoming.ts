// Which branches have something the branch you're on doesn't: their latest
// version isn't among its versions. Branches (Bring into…) and the tab's
// count both ask.
import type { Branch, Version } from './types'

export function withSomethingNew(branches: Branch[], versions: Version[]): (b: Branch) => boolean {
  const all = new Map(versions.map(v => [v.id, v]))
  const seen = new Set<string>()
  const todo = [branches.find(b => b.current)?.head ?? '']
  while (todo.length) {
    const id = todo.pop()!
    if (!id || seen.has(id)) continue
    seen.add(id)
    todo.push(...(all.get(id)?.parents ?? []))
  }
  const known = all.size > 0
  return b => !!b.head && !b.current && (!known || !seen.has(b.head))
}
