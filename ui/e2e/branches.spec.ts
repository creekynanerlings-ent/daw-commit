// Branches with a group in front (idea/…, mix/…), the clash rule, switching.
import { expect, open, tab, test } from './fixtures'

test('start idea/louder chorus: named as it says, and you are on it', async ({ page, song }) => {
  await open(page, song)
  await tab(page, 'Branches').click()
  await expect(page.getByLabel('Group')).toHaveValue('idea')
  await page.getByLabel('New branch name').fill('louder chorus')
  await expect(page.getByText('It will be called “idea/louder chorus”')).toBeVisible()
  await page.getByRole('button', { name: 'Start branch' }).click()
  await expect(page.getByText(/on idea\/louder chorus/).first()).toBeVisible()
})

test('a group typed: mix/…', async ({ page, song }) => {
  await open(page, song)
  await tab(page, 'Branches').click()
  await page.getByLabel('Group').fill('Mix')
  await page.getByLabel('New branch name').fill('warmer')
  await expect(page.getByText('It will be called “mix/warmer”')).toBeVisible()
})

test('your own group, then suggested, and no "/" in the name', async ({ page, song }) => {
  await open(page, song)
  await tab(page, 'Branches').click()
  const name = page.getByLabel('New branch name')
  await name.fill('feat/bass')
  await expect(page.getByText(/Use the two boxes/)).toBeVisible()
  await expect(page.getByRole('button', { name: 'Start branch' })).toBeDisabled()
  await page.getByLabel('Group').fill('vocals')
  await name.fill('take 2')
  await expect(page.getByText('It will be called “vocals/take 2”')).toBeVisible()
  await page.getByRole('button', { name: 'Start branch' }).click()
  await expect(page.getByText(/on vocals\/take 2/).first()).toBeVisible()
  await expect(page.getByRole('list', { name: 'vocals' })).toContainText('take 2')
  await expect(page.locator('datalist option[value="vocals"]')).toHaveCount(1)
})

test('another branch in a group: the + on its heading, and the group is kept for next time', async ({ page, song }) => {
  await open(page, song)
  await tab(page, 'Branches').click()
  await page.getByLabel('Group').fill('')
  await page.getByRole('button', { name: 'Start a branch in idea' }).click()
  await expect(page.getByLabel('Group')).toHaveValue('idea')
  await expect(page.getByLabel('New branch name')).toBeFocused()
  await page.getByLabel('Group').fill('vocals')
  await page.getByLabel('New branch name').fill('take 1')
  await page.getByRole('button', { name: 'Start branch' }).click()
  await expect(page.getByText(/on vocals\/take 1/).first()).toBeVisible()
  await page.reload()
  await tab(page, 'Branches').click()
  await expect(page.getByLabel('Group')).toHaveValue('vocals')
  await page.evaluate(() => localStorage.removeItem('dcm.branch-group')) // (the computer's setting: put back)
})

test('a branch can’t be named like a group that has branches (as in Git)', async ({ page, song }) => {
  await open(page, song)
  await tab(page, 'Branches').click()
  await page.getByLabel('Group').fill('')
  await page.getByLabel('New branch name').fill('idea')
  await expect(page.getByText(/There’s a branch “idea\/slower”, so “idea” is the name of a group/)).toBeVisible()
  await expect(page.getByRole('button', { name: 'Start branch' })).toBeDisabled()
})

test('branches are listed by group, and switching goes there and back', async ({ page, song }) => {
  await open(page, song)
  await tab(page, 'Branches').click()
  const ideas = page.getByRole('list', { name: 'Ideas' })
  await expect(ideas).toContainText('slower')
  await ideas.getByRole('button', { name: 'Switch' }).click()
  await expect(page.getByText(/on idea\/slower/).first()).toBeVisible()
  await page.getByRole('list', { name: 'Branches' }).getByRole('button', { name: 'Switch' }).click()
  await expect(page.getByText(/on main/).first()).toBeVisible()
})
