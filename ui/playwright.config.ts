// Browser tests (Playwright): the built page against a real engine, in
// WebKit (the Mac plug-in's web view) and Chromium (the engine behind
// Windows' WebView2). `npm run e2e`; one browser: `npm run e2e -- --project=webkit`.
// The engine (tests/e2e/serve.py) runs in a scratch folder with a demo song,
// never the user's settings or songs, and Live looks closed to it.
import { defineConfig, devices } from '@playwright/test'
import { mkdtempSync } from 'node:fs'
import { tmpdir } from 'node:os'
import { join } from 'node:path'

// (Set once, in the runner: the workers inherit it.)
process.env.DCM_E2E_DIR ??= mkdtempSync(join(tmpdir(), 'dcm-e2e-'))
const dir = process.env.DCM_E2E_DIR
const port = Number(process.env.DCM_E2E_PORT ?? 8799)
const size = { width: 900, height: 620 } // (the plug-in window's size)

export default defineConfig({
  testDir: 'e2e',
  workers: 1, // (one engine; each test has a song of its own)
  timeout: 60_000,
  expect: { timeout: 10_000 },
  retries: process.env.CI ? 1 : 0,
  forbidOnly: !!process.env.CI,
  reporter: process.env.CI ? [['list'], ['html', { open: 'never' }]] : 'list',
  use: { baseURL: `http://127.0.0.1:${port}`, viewport: size, trace: 'retain-on-failure', colorScheme: 'dark' },
  projects: [
    { name: 'webkit', use: { ...devices['Desktop Safari'], viewport: size } },
    { name: 'chromium', use: { ...devices['Desktop Chrome'], viewport: size } },
  ],
  webServer: {
    command: `uv run python -m tests.e2e.serve "${dir}" ${port}`,
    cwd: '..',
    url: `http://127.0.0.1:${port}/api/hello?nonce=e2e`,
    timeout: 180_000,
    reuseExistingServer: false,
    stdout: 'ignore',
    stderr: 'pipe',
  },
})
