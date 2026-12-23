import { existsSync } from 'node:fs'
import { resolve } from 'node:path'
import { defineConfig } from '@playwright/test'
if (!process.env.PLAYWRIGHT_BROWSERS_PATH && existsSync('.local/browsers')) {
  process.env.PLAYWRIGHT_BROWSERS_PATH = resolve('.local/browsers')
}
const edge =
  process.platform === 'win32' &&
  existsSync('C:/Program Files (x86)/Microsoft/Edge/Application/msedge.exe')
export default defineConfig({
  projects: [
    { name: 'Chromium', use: { browserName: 'chromium' } },
    { name: 'Firefox', use: { browserName: 'firefox' } },
    { name: 'WebKit', use: { browserName: 'webkit' } },
    ...(edge ? [{ name: 'Edge', use: { browserName: 'chromium', channel: 'msedge' } }] : []),
  ],
  testDir: './tests',
  testMatch: '**/*.spec.mjs',
  workers: 1,
  timeout: 30000,
  use: {
    baseURL: 'http://127.0.0.1:4173',
    actionTimeout: 8000,
    colorScheme: 'light',
  },
  webServer: {
    command: 'node scripts/test-server.mjs',
    url: 'http://127.0.0.1:4173',
    reuseExistingServer: false,
  },
})
