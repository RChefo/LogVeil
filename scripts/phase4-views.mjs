import { chromium } from 'playwright'
import { preview } from 'vite'
import { mkdirSync, writeFileSync } from 'node:fs'

const concepts = process.argv.includes('--concepts')
const folder = concepts ? '.local/phase4/concepts' : 'docs/phase4/screens'
mkdirSync(folder, { recursive: true })
const server = await preview({
  root: 'apps/web',
  preview: { host: '127.0.0.1', port: 4185, strictPort: true },
})
const browser = await chromium.launch({ channel: 'chrome' })
const observations = []
try {
  for (const [device, width, height] of [
    ['desktop', 1440, 960],
    ['tablet', 820, 1180],
    ['mobile', 390, 844],
  ]) {
    const page = await browser.newPage({
      viewport: { width, height },
      colorScheme: 'light',
      reducedMotion: 'reduce',
    })
    const failures = []
    page.on('pageerror', (e) => failures.push(e.name))
    const base = 'http://127.0.0.1:4185/#/'
    await page.goto(base + 'docs')
    await page.locator('article').waitFor()
    const topics = await page
      .locator('nav[aria-label=Documentation] a')
      .evaluateAll((links) =>
        links
          .map((a) => a.hash.slice(2))
          .filter((x) => x.startsWith('docs/') && x !== 'docs/start'),
      )
    const capture = async (file, fullPage = true) =>
      page.screenshot({
        path: folder + '/' + device + '-' + file + '.png',
        fullPage,
        animations: 'disabled',
      })
    for (const route of concepts
      ? ['home']
      : ['home', 'docs', 'playground', 'benchmarks', ...topics]) {
      await page.goto(base + route)
      await page.reload()
      if (route === 'home' || route === 'playground') await page.getByText('3 changed').waitFor()
      await page.locator('h1').waitFor()
      await page.evaluate(() => globalThis.document.fonts.ready)
      await page.waitForTimeout(180)
      const data = await page.evaluate(() => {
        const doc = globalThis.document
        return {
          width: doc.documentElement.scrollWidth,
          height: doc.documentElement.scrollHeight,
          title: doc.querySelector('h1').textContent,
        }
      })
      if (data.width > width || failures.length) throw Error('Check ' + device + ' ' + route)
      observations.push({ device, route, ...data })
      const name = route.replace('/', '-')
      await capture(name, !concepts)
      if (concepts) {
        await page.addStyleTag({
          content: `.front .trace{display:none}.hero{display:block;text-align:center}.hero h1 br{display:none}.hero h1 em{margin-left:.25em}.hero .eyebrow,.ctas{justify-content:center}.hero p{margin:auto}.hero .demo{margin:26px auto 0;max-width:850px;text-align:left}.hero{padding-block:30px}.hero h1{font-size:clamp(44px,5.4vw,76px)}`,
        })
        await capture('centered', false)
      } else if (!route.includes('/')) {
        if (route === 'home') {
          await page.getByRole('button', { name: 'Python', exact: true }).click()
          await page.getByRole('button', { name: 'Preview result' }).click()
          await page.locator('.sdk-result code').waitFor()
          await capture('python')
        }
        if (route === 'playground') {
          await page.getByText('Rules (0)').click()
          await page.getByRole('combobox', { name: 'Action', exact: true }).selectOption('mask')
          await capture('rules')
          if (width < 850) await page.getByRole('button', { name: /^output$/i }).click()
        }
        await page.getByLabel('Switch theme').click()
        await page.waitForTimeout(150)
        await capture(name + '-dark')
      }
    }
    await page.close()
  }
  writeFileSync(folder + '/measurements.json', JSON.stringify(observations, null, 2) + '\n')
} finally {
  await browser.close()
  server.httpServer.close()
}
