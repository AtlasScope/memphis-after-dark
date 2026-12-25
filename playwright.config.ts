import { defineConfig, devices } from '@playwright/test'

/** Runs against a server that is already up, or starts one. E2E_URL points it at a deployed copy. */
const url = process.env['E2E_URL'] ?? 'http://127.0.0.1:5173/'

export default defineConfig({
  testDir: 'e2e',
  // Not "*.spec.ts": those belong to the unit tests.
  testMatch: '**/*.e2e.ts',
  // Generous on purpose: drawing in software on a busy machine can take half a second a frame.
  timeout: 240_000,
  expect: { timeout: 30_000 },
  workers: 1,
  reporter: 'list',
  use: {
    baseURL: url,
    trace: 'retain-on-failure',
    // Machines without graphics hardware draw in software: slow, but the same picture.
    launchOptions: { args: ['--enable-unsafe-swiftshader', '--ignore-gpu-blocklist'] },
  },
  projects: [
    { name: 'desktop', testMatch: 'desk.e2e.ts', use: { viewport: { width: 1280, height: 720 } } },
    { name: 'phone', testMatch: 'phone.e2e.ts', use: { ...devices['Pixel 7'], deviceScaleFactor: 1 } },
  ],
  ...(process.env['E2E_URL'] ? {} : { webServer: { command: 'npm run dev', url, reuseExistingServer: true, timeout: 60_000 } }),
})
