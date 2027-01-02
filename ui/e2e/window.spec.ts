// The window itself: tasks, tabs you can drag (kept by the engine), dark
// and light, and a window with the wrong token.
import { expect, open, tab, test } from './fixtures'

test('add a task, tick it, and it stays ticked after reopening', async ({ page, song }) => {
  await open(page, song)
  await tab(page, 'Tasks').click()
  const add = page.locator('#panel-tasks').getByRole('textbox', { name: 'New task', exact: true })
  await add.fill('Bounce the stems')
  await add.press('Enter')
  const task = page.getByRole('checkbox', { name: /Bounce the stems/ })
  await expect(task).toBeVisible()
  await task.check()
  await expect(task).toBeChecked()
  await open(page, song)
  await tab(page, 'Tasks').click()
  await expect(page.getByRole('checkbox', { name: /Bounce the stems/ })).toBeChecked()
})

test('drag a tab to move it; the order is kept, and Reset tab order puts it back', async ({ page, song }) => {
  await open(page, song)
  const names = () => page.getByRole('tab').evaluateAll(ts => ts.map(t => t.id.replace('tab-', '')))
  await expect.poll(names).toEqual(['changes', 'tasks', 'branches', 'history'])
  await tab(page, 'History').dragTo(tab(page, 'Changes'))
  await expect.poll(names).toEqual(['history', 'changes', 'tasks', 'branches'])
  await open(page, song)
  expect(await names()).toEqual(['history', 'changes', 'tasks', 'branches'])
  await page.getByRole('button', { name: 'More', exact: true }).click()
  await page.getByRole('menuitem', { name: 'Reset tab order' }).click()
  await expect.poll(names).toEqual(['changes', 'tasks', 'branches', 'history'])
})

test('Light and Dark in the ⋯ menu change the window', async ({ page, song }) => {
  await open(page, song)
  const bg = () => page.evaluate(() => getComputedStyle(document.body).backgroundColor)
  const set = async (name: string) => {
    await page.getByRole('button', { name: 'More', exact: true }).click()
    await page.getByRole('menuitemradio', { name }).click()
  }
  await set('Dark') // (the setting is the computer's: another test may have left it Light)
  await expect(page.getByRole('button', { name: 'More', exact: true })).toBeVisible()
  const dark = await bg()
  await set('Light')
  await expect.poll(bg).not.toBe(dark)
  await set('Dark')
  await expect.poll(bg).toBe(dark)
})

test('a window with the wrong token says it is out of date', async ({ page, song }) => {
  await page.goto(`/?view=plugin&project=${encodeURIComponent(song)}#t=not-the-token`)
  await expect(page.getByText('This window is out of date.').first()).toBeVisible()
})

test('the help line says what a control does, and clears after a click', async ({ page, song }) => {
  await open(page, song)
  const line = page.locator('.helpline')
  await tab(page, 'History').click()
  await page.mouse.move(5, 5) // (away from everything)
  await expect(line).toHaveText('') // (a click's focus doesn't keep the tab's text there)
  await tab(page, 'Tasks').hover()
  await expect(line).toHaveText(/Drag to move it/)
  await page.mouse.move(5, 5)
  await expect(line).toHaveText('')
  await tab(page, 'History').focus()
  await page.keyboard.press('ArrowLeft') // (the keyboard's focus shows it)
  await expect(line).toHaveText(/Alt\+/)
})
