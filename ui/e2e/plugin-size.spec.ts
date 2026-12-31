// The window at the plug-in's own size in Live (680 × 480): nothing runs
// past its right edge, however long a name, and History's layout holds
// still (it once flipped between one and two columns, for ever, as its
// scrollbar came and went, so rows moved under the pointer).
import { writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { expect, open, tab, test } from './fixtures'

test.use({ viewport: { width: 680, height: 480 } })

const past = (page: import('@playwright/test').Page) => page.evaluate(() => {
  const w = document.documentElement.clientWidth
  return [...document.querySelectorAll('body *')].filter(e => e.getBoundingClientRect().right > w + 1)
    .slice(0, 3).map(e => `${e.tagName}.${e.className}`)
})

test('nothing runs past the window on any tab, with a very long name', async ({ page, song }) => {
  writeFileSync(join(song, `${'a very long name for a file of lyrics '.repeat(6)}.txt`), 'words')
  await open(page, song)
  expect(await past(page)).toEqual([])
  for (const name of ['Tasks', 'Branches', 'History']) {
    await tab(page, name).click()
    expect(await past(page), name).toEqual([])
  }
  await page.locator('button.version', { hasText: 'Vital, brighter' }).click()
  await page.getByRole('button', { name: 'Tracks', exact: true }).click()
  await expect(page.getByRole('list', { name: /^Tracks in/ })).toBeVisible()
  expect(await past(page), 'tracks').toEqual([])
})

test('History holds still at this size', async ({ page, song }) => {
  await open(page, song)
  await tab(page, 'History').click()
  await page.locator('button.version', { hasText: 'Vital, brighter' }).click()
  const tracks = page.getByRole('button', { name: 'Tracks', exact: true })
  await expect(tracks).toBeVisible()
  const ys = []
  for (let i = 0; i < 8; i++) {
    ys.push(Math.round((await tracks.boundingBox())!.y))
    await page.waitForTimeout(100)
  }
  expect(new Set(ys).size, `Tracks moved: ${ys}`).toBe(1)
})
