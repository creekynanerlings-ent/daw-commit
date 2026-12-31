// What every browser test shares: a fresh copy of the demo song, and the
// page opened on it as the plug-in shows it (?view=plugin, with the
// engine's token in #t=, as the plug-in passes it).
import { test as base, expect, type Page } from '@playwright/test'
import { cpSync, readFileSync } from 'node:fs'
import { join } from 'node:path'

const dir = process.env.DCM_E2E_DIR!
let made = 0

/** The engine's token, from its engine.json in the scratch config folder. */
export function token(): string {
  return JSON.parse(readFileSync(join(dir, 'config', 'engine.json'), 'utf8')).token
}

/** Opens the window on song; waits for its tabs. */
export async function open(page: Page, song: string, t: string = token()): Promise<void> {
  await page.goto(`/?view=plugin&project=${encodeURIComponent(song)}#t=${t}`)
  await expect(page.getByRole('tab', { name: /^Changes/ })).toBeVisible()
}

/** The tab named name (its count, if any, after). */
export const tab = (page: Page, name: string) => page.getByRole('tab', { name: new RegExp(`^${name}`) })

export const test = base.extend<{ song: string }>({
  // A copy of the demo song for this test (see tests/e2e/serve.py).
  song: async ({}, use, info) => {
    const p = join(dir, 'songs', `${info.project.name}-${++made}`, 'Song Project')
    cpSync(join(dir, 'template', 'Song Project'), p, { recursive: true })
    await use(p)
  },
})

export { expect }
