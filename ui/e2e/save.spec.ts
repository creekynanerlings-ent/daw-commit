// Saving a version, and throwing a change away (then Undo).
import { expect, open, tab, test } from './fixtures'

test('save a version: it shows first in History, and Changes is empty', async ({ page, song }) => {
  await open(page, song)
  await tab(page, 'Changes').click()
  await expect(page.getByText('notes.txt')).toBeVisible()
  await page.getByLabel('What changed', { exact: true }).fill('New notes')
  await page.getByRole('button', { name: 'Save version' }).click()
  await expect(page.getByText('notes.txt')).toHaveCount(0)
  await tab(page, 'History').click()
  await expect(page.locator('button.version').first()).toContainText('New notes')
})

test('discard a change, then Undo brings it back', async ({ page, song }) => {
  await open(page, song)
  await tab(page, 'Changes').click()
  await page.getByRole('button', { name: 'Discard' }).first().click()
  const undo = page.getByRole('button', { name: 'Undo' })
  await expect(undo).toBeVisible()
  await expect(page.getByText('Discarded your changes to notes.txt')).toBeVisible()
  await expect(page.getByRole('button', { name: 'Discard' })).toHaveCount(0) // (nothing left to throw away)
  await undo.click()
  await expect(page.getByRole('button', { name: 'Discard' })).toHaveCount(1)
})
