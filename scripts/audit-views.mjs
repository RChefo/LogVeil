import { chromium } from 'playwright'
import { preview } from 'vite'
import { mkdirSync, writeFileSync } from 'node:fs'
const folder = 'docs/phase2/screens'
mkdirSync(folder, { recursive: true })
const server = await preview({
  root: 'apps/web',
  preview: { host: '127.0.0.1', port: 4185, strictPort: true },
})
const browser = await chromium.launch({ channel: 'chrome' })
try {
  const observations = []
  for (const [device, width, height] of [
    ['desktop', 1440, 960],
    ['tablet', 820, 1180],
    ['mobile', 390, 844],
  ]) {
    for (const route of ['home', 'docs', 'playground', 'benchmarks']) {
      const page = await browser.newPage({ viewport: { width, height }, colorScheme: 'light' })
      await page.goto('http://127.0.0.1:4185/#/' + route)
      if (route === 'home' || route === 'playground') await page.getByText('3 changed').waitFor()
      await page.evaluate(() => globalThis.document.fonts.ready)
      await page.waitForTimeout(200)
      const data = await page.evaluate(() => {
        const doc = globalThis.document
        return {
          scrollWidth: doc.documentElement.scrollWidth,
          scrollHeight: doc.documentElement.scrollHeight,
          smallControls: [...doc.querySelectorAll('button,a,select')]
            .filter((el) => el.clientWidth && el.getBoundingClientRect().height < 44)
            .map((el) => el.innerText || el.ariaLabel),
          title: globalThis.getComputedStyle(doc.querySelector('h1')).fontSize,
        }
      })
      observations.push({ device, width, height, route, ...data })
      await page.screenshot({ path: folder + '/' + device + '-' + route + '.png', fullPage: true })
      if (route === 'playground') {
        await page.getByText('Rules (0)').click()
        await page.getByRole('combobox', { name: 'Action', exact: true }).selectOption('mask')
        await page.screenshot({ path: folder + '/' + device + '-rules.png', fullPage: true })
      }
      await page.close()
    }
  }
  writeFileSync(folder + '/measurements.json', JSON.stringify(observations, null, 2) + '\n')
} finally {
  await browser.close()
  server.httpServer.close()
}
