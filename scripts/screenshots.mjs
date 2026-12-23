import { chromium } from 'playwright'
import { preview } from 'vite'
import { mkdirSync } from 'node:fs'
const path = process.argv[2] ?? 'docs/screenshots'
mkdirSync(path, { recursive: true })
const server = await preview({
  root: 'apps/web',
  preview: { host: '127.0.0.1', port: 4178, strictPort: true },
})
const browser = await chromium.launch({ channel: process.env.CI ? undefined : 'chrome' })
try {
  for (const [name, route, width, height, theme] of [
    ['home', 'home', 1440, 1000, 'light'],
    ['playground', 'playground', 1440, 1000, 'light'],
    ['docs', 'docs', 1280, 960, 'light'],
    ['mobile', 'home', 390, 844, 'light'],
    ['mobile-playground', 'playground', 390, 844, 'dark'],
    ['dark', 'home', 1366, 950, 'dark'],
    ['benchmarks', 'benchmarks', 1366, 900, 'light'],
  ]) {
    const page = await browser.newPage({ viewport: { width, height }, colorScheme: theme })
    page.on('pageerror', (e) => console.error(e.name))
    await page.goto('http://127.0.0.1:4178/#/' + route)
    if (route === 'playground' || route === 'home') await page.getByText('3 changed').waitFor()
    await page.evaluate(() => globalThis.document.fonts.ready)
    await page.waitForTimeout(220)
    if (name === 'home') {
      await page.setViewportSize({ width: 1280, height: 640 })
      await page.addStyleTag({
        content: `.nav{border-bottom:none;height:120px}.nav nav,.right,.hero p,.ctas,.demo,.about,.foot{display:none}.hero{padding-top:48px}.hero h1{font-size:82px}.wordmark{font-size:39px}.wordmark svg{width:50px;height:44px}.eyebrow{font-size:15px}`,
      })
      await page.screenshot({ path: 'docs/brand/social.png' })
      await page.reload()
      await page.setViewportSize({ width, height })
      await page.getByText('3 changed').waitFor()
      await page.evaluate(() => globalThis.document.fonts.ready)
    }
    await page.screenshot({ path: path + '/' + name + '.png', fullPage: true })
    await page.close()
  }
} finally {
  await browser.close()
  server.httpServer.close()
}
