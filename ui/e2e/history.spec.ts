// History: search, milestones and tags, one track's story, bringing a track back.
import { expect, open, tab, test } from './fixtures'
import type { Page } from '@playwright/test'

const version = (page: Page, title: string) => page.locator('button.version', { hasText: title })

test('search finds versions by their words', async ({ page, song }) => {
  await open(page, song)
  await tab(page, 'History').click()
  await expect(page.locator('button.version')).toHaveCount(5) // (all branches: idea/slower's too)
  await page.getByLabel('Search versions').fill('bounce')
  await expect(page.locator('button.version')).toHaveCount(1)
  await expect(page.locator('button.version')).toContainText('First bounce')
})

test('a milestone and a tag show on their versions; Milestones only hides the rest', async ({ page, song }) => {
  await open(page, song)
  await tab(page, 'History').click()
  await expect(version(page, 'First bounce')).toContainText('Demo')
  await expect(version(page, 'Vital, brighter')).toContainText('rough')
  await page.getByRole('button', { name: 'Filter' }).click() // (folded until asked for)
  await page.getByRole('button', { name: 'Milestones only' }).click()
  await expect(page.locator('button.version')).toHaveCount(1)
})

test('a set’s tracks say which version last changed them', async ({ page, song }) => {
  await open(page, song)
  await tab(page, 'History').click()
  await version(page, 'Vital, brighter').click()
  await page.getByRole('button', { name: 'Tracks' }).click()
  const tracks = page.getByRole('list', { name: /^Tracks in Song.als/ })
  await expect(tracks.locator('li', { hasText: 'Vital, brighter' })).toContainText('changed here')
  await expect(tracks.locator('li').filter({ hasText: /changed \d+ versions? before/ }).first()).toBeVisible()
})

test('bring back one track from an old version: the song shows it changed', async ({ page, song }) => {
  await open(page, song)
  await tab(page, 'History').click()
  await version(page, 'First version').click()
  await page.getByRole('button', { name: 'Tracks' }).click()
  const vital = page.getByRole('list', { name: /^Tracks in Song.als/ }).locator('li').filter({ hasText: /^.*Vital(?!,)/ }).first()
  await vital.getByRole('button', { name: 'Bring back…' }).click()
  await page.getByRole('group', { name: /^Bring back/ }).getByRole('button', { name: 'Bring back', exact: true }).click()
  await tab(page, 'Changes').click()
  await expect(page.locator('#panel-changes details.files > summary')).toHaveText(/^\d+ files?$/) // (the song's change first, its file folded under it)
  await expect(page.getByRole('tabpanel', { name: /Changes/ }).getByText(/Vital/).first()).toBeVisible()
})
