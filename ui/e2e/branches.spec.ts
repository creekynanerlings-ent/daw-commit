// Branches with a kind in front (idea/…, mix/…), the clash rule, switching.
import { expect, open, tab, test } from './fixtures'

test('start idea/louder chorus: named as it says, and you are on it', async ({ page, song }) => {
  await open(page, song)
  await tab(page, 'Branches').click()
  await page.getByLabel('Kind of branch').selectOption('idea')
  await page.getByLabel('New branch name').fill('louder chorus')
  await expect(page.getByText('It will be called “idea/louder chorus”')).toBeVisible()
  await page.getByRole('button', { name: 'Start branch' }).click()
  await expect(page.getByText(/on idea\/louder chorus/).first()).toBeVisible()
})

test('a milestone kind: mix/…', async ({ page, song }) => {
  await open(page, song)
  await tab(page, 'Branches').click()
  await page.getByLabel('Kind of branch').selectOption('milestone')
  await page.getByLabel('Milestone', { exact: true }).selectOption('Mix')
  await page.getByLabel('New branch name').fill('warmer')
  await expect(page.getByText('It will be called “mix/warmer”')).toBeVisible()
})

test('a branch can’t be named like a kind that has branches (as in Git)', async ({ page, song }) => {
  await open(page, song)
  await tab(page, 'Branches').click()
  await page.getByLabel('Kind of branch').selectOption('none')
  await page.getByLabel('New branch name').fill('idea')
  await expect(page.getByText(/There’s a branch “idea\/slower”, so “idea” is the name of a kind/)).toBeVisible()
  await expect(page.getByRole('button', { name: 'Start branch' })).toBeDisabled()
})

test('branches are grouped by kind, and switching goes there and back', async ({ page, song }) => {
  await open(page, song)
  await tab(page, 'Branches').click()
  const ideas = page.getByRole('list', { name: 'Ideas' })
  await expect(ideas).toContainText('slower')
  await ideas.getByRole('button', { name: 'Switch' }).click()
  await expect(page.getByText(/on idea\/slower/).first()).toBeVisible()
  await page.getByRole('list', { name: 'Branches' }).getByRole('button', { name: 'Switch' }).click()
  await expect(page.getByText(/on main/).first()).toBeVisible()
})
