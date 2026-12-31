// Listening to a version's bounce in the window: WAV, AIFF (converted by
// the engine), and A/B between two.
import { expect, open, tab, test } from './fixtures'

test('listen to a WAV, then an AIFF from another version, and A/B them', async ({ page, song }) => {
  await open(page, song)
  await tab(page, 'History').click()
  await page.locator('button.version', { hasText: 'First bounce' }).click()
  await page.getByRole('button', { name: '▶ Listen' }).click()
  const player = page.getByRole('region', { name: 'Listen' })
  await expect(player).toBeVisible()
  await expect(player.getByText(/can’t be played/)).toHaveCount(0)
  await expect(player.locator('canvas.wave')).toBeVisible() // (the waveform: the browser decoded it)
  // (it plays: the position moves on, as the page sees the audio element)
  await player.getByRole('button', { name: 'Play', exact: true }).click()
  await expect.poll(async () => Number(await player.getByLabel('Position').inputValue()), { timeout: 10_000 }).toBeGreaterThan(0.2)
  await player.getByRole('button', { name: 'Pause', exact: true }).click()

  await page.locator('button.version', { hasText: 'Vital, brighter' }).click()
  await page.getByRole('button', { name: '▶ Listen' }).click()
  const ab = player.getByRole('radiogroup', { name: 'Which one plays' })
  await expect(ab.getByRole('radio')).toHaveCount(2)
  await expect(player.getByText(/can’t be played/)).toHaveCount(0)
  await ab.getByRole('radio').first().click()
  await expect(ab.getByRole('radio').first()).toHaveAttribute('aria-checked', 'true')
  await player.getByRole('button', { name: 'Close the player' }).click()
  await expect(player).toHaveCount(0)
})
