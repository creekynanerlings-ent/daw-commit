// Find when it broke: going to versions in between until the one that broke it.
import { expect, open, test } from './fixtures'
import type { Locator } from '@playwright/test'

/** Picks the option that starts with text (the options also have a date). */
async function pick(select: Locator, text: string) {
  const value = await select.locator('option', { hasText: text }).first().getAttribute('value')
  await select.selectOption(value!)
}

test('find when it broke, then back to the latest', async ({ page, song }) => {
  await open(page, song)
  await page.getByRole('button', { name: 'More', exact: true }).click()
  await page.getByRole('menuitem', { name: 'Find when it broke…' }).click()
  const dialog = page.getByRole('dialog', { name: 'Find when it broke' })
  await pick(dialog.getByLabel('Where it sounded right'), 'First version')
  await pick(dialog.getByLabel("Where it's wrong"), 'Lyrics')
  await dialog.getByRole('button', { name: 'Start' }).click()
  const bar = page.getByRole('region', { name: 'Find when it broke' })
  const wrong = bar.getByRole('button', { name: "It's wrong here" })
  await expect(wrong).toBeVisible()
  for (let i = 0; i < 4 && !(await bar.getByText('It broke in').isVisible()); i++) {
    await expect(wrong).toBeEnabled()
    await wrong.click()
    await expect(bar.getByText('It broke in').or(wrong)).toBeVisible()
  }
  await expect(bar).toContainText('It broke in “First bounce”')
  await bar.getByRole('button', { name: 'Back to latest' }).click()
  await expect(bar).toHaveCount(0)
})
