import { chromium } from 'playwright'
import { pathToFileURL } from 'node:url'
import { resolve } from 'node:path'
import assert from 'node:assert/strict'

const browser = await chromium.launch({ channel: 'chrome' })
try {
  const folder = 'docs/phase4'
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } })
  await page.goto(pathToFileURL(resolve(folder + '/gallery.html')).href)
  assert.ok(
    await page.evaluate(() => [...globalThis.document.images].every((i) => i.naturalWidth > 0)),
  )
  await page.locator('#home').screenshot({ path: folder + '/overview.png' })
  await page.addStyleTag({
    content:
      'body{max-width:none;padding:0;display:grid;grid-template-columns:repeat(4,1fr);gap:20px}nav,p,h1{display:none}section{padding:0;margin:0;overflow:hidden}section div{display:block}section img{max-height:380px;object-fit:cover;object-position:top}h2{font-size:15px}section a:not(:first-child){display:none}',
  })
  await page.screenshot({ path: '.local/phase4/overview.png', fullPage: true })
  for (const [device, width, height] of [
    ['desktop', 1250, 920],
    ['mobile', 390, 844],
  ]) {
    await page.setViewportSize({ width, height })
    await page.goto(pathToFileURL(resolve('.local/phase4/readme.html')).href)
    assert.equal(await page.evaluate(() => globalThis.document.documentElement.scrollWidth), width)
    assert.ok(
      await page.evaluate(() => [...globalThis.document.images].every((i) => i.naturalWidth > 0)),
    )
    await page.screenshot({ path: folder + '/readme-' + device + '.png', fullPage: true })
    await page.screenshot({ path: '.local/phase4/readme-' + device + '.png' })
  }
} finally {
  await browser.close()
}
