import { chromium } from 'playwright'
import { resolve } from 'node:path'
import { pathToFileURL } from 'node:url'
const browser = await chromium.launch()
try {
  const page = await browser.newPage({ viewport: { width: 1380, height: 1000 } })
  for (const route of ['gallery', 'concepts']) {
    await page.goto(pathToFileURL(resolve('docs/phase2/' + route + '.html')).href)
    if (route === 'gallery') {
      const loaded = await page.evaluate(() =>
        [...globalThis.document.images].every((img) => img.naturalWidth > 0),
      )
      if (!loaded) throw Error('Missing local captures')
      await page.locator('#home').screenshot({ path: 'docs/phase2/screens/comparison.png' })
    } else await page.screenshot({ path: 'docs/phase2/screens/concepts.png', fullPage: true })
  }
} finally {
  await browser.close()
}
