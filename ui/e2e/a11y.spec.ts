// Accessibility in a real browser (axe, with colour contrast, which jsdom
// can't check): every tab, the ⋯ menu, a dialog, a version's tracks and the
// player, in dark and in light; and the smallest plug-in window with text
// at 200%, where nothing may be cut off sideways.
import { expect, open, tab, test } from './fixtures'
import type { Page } from '@playwright/test'
import { join } from 'node:path'

const AXE = join(process.cwd(), 'node_modules', 'axe-core', 'axe.min.js')
type Result = { id: string; impact: string; nodes: { target: string[]; failureSummary: string }[] }

/** axe on the page as it is now: the problems, in words (none: []). */
async function problems(page: Page, where: string): Promise<string[]> {
  if (!(await page.evaluate(() => 'axe' in window))) await page.addScriptTag({ path: AXE })
  const found: Result[] = await page.evaluate(async () => {
    const r = await (window as unknown as { axe: { run: (n: Node, o: object) => Promise<{ violations: unknown[] }> } })
      .axe.run(document.body, { rules: { region: { enabled: false } } })
    return r.violations as Result[]
  })
  return found.flatMap(v => v.nodes.map(n => `${where}: ${v.id} (${v.impact}) at ${n.target.join(' ')}: ${n.failureSummary}`))
}

async function everyScreen(page: Page, song: string, mode: string): Promise<string[]> {
  const out: string[] = []
  await open(page, song)
  for (const name of ['Changes', 'Tasks', 'Branches', 'History']) {
    await tab(page, name).click()
    await page.waitForTimeout(150) // (transitions settle)
    out.push(...await problems(page, `${mode} ${name}`))
  }
  await page.locator('button.version', { hasText: 'Vital, brighter' }).click()
  await page.getByRole('button', { name: 'Tracks' }).click()
  await expect(page.getByRole('list', { name: /^Tracks in Song.als/ })).toBeVisible()
  await page.getByRole('button', { name: '▶ Listen' }).click()
  await expect(page.getByRole('region', { name: 'Listen' })).toBeVisible()
  out.push(...await problems(page, `${mode} a version's tracks and the player`))
  await page.getByRole('button', { name: 'More', exact: true }).click()
  out.push(...await problems(page, `${mode} the ⋯ menu`))
  await page.getByRole('menuitem', { name: 'Find when it broke…' }).click()
  await expect(page.getByRole('dialog')).toBeVisible()
  out.push(...await problems(page, `${mode} Find when it broke`))
  return out
}

for (const mode of ['dark', 'light'] as const) {
  test(`no accessibility problems on any screen, ${mode}`, async ({ page, song }) => {
    await page.emulateMedia({ colorScheme: mode })
    await open(page, song)
    await page.getByRole('button', { name: 'More', exact: true }).click()
    await page.getByRole('menuitemradio', { name: mode === 'dark' ? 'Dark' : 'Light' }).click()
    expect(await everyScreen(page, song, mode)).toEqual([])
    if (mode === 'light') { // (put the computer's setting back for the other tests)
      await page.keyboard.press('Escape')
      await page.getByRole('button', { name: 'More', exact: true }).click()
      await page.getByRole('menuitemradio', { name: 'Dark' }).click()
    }
  })
}

test('the smallest window with text at 200%: nothing cut off sideways', async ({ page, song }) => {
  await page.setViewportSize({ width: 520, height: 260 }) // (the plug-in window's smallest)
  await open(page, song)
  await page.addStyleTag({ content: 'html { font-size: 200% !important }' })
  const sideways = () => page.evaluate(() => document.documentElement.scrollWidth - window.innerWidth)
  for (const name of ['Changes', 'Tasks', 'Branches', 'History']) {
    await tab(page, name).click()
    await page.waitForTimeout(150)
    expect(await sideways(), `${name}: wider than the window`).toBeLessThanOrEqual(0)
    expect(await problems(page, `200% ${name}`)).toEqual([])
  }
})
