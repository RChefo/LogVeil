import { chromium } from 'playwright'
import { preview } from 'vite'
import { mkdirSync } from 'node:fs'
const server = await preview({
  root: 'apps/web',
  preview: { host: '127.0.0.1', port: 4186, strictPort: true },
})
const browser = await chromium.launch({ channel: 'chrome' })
try {
  const page = await browser.newPage({
    viewport: { width: 1280, height: 640 },
    colorScheme: 'light',
  })
  await page.goto('http://127.0.0.1:4186/')
  await page.getByText('3 changed').waitFor()
  mkdirSync('docs/brand', { recursive: true })
  await page.evaluate(() => {
    const d = globalThis.document
    const mark = d.querySelector('.wordmark'),
      ribbon = d.querySelector('.trace')
    d.querySelector('.app').replaceChildren(mark, ribbon)
    const title = d.createElement('h1')
    title.innerHTML = 'Keep the logs.<br><em>Veil the secrets.</em>'
    const line = d.createElement('p')
    line.textContent = 'Local redaction for JSON and NDJSON'
    d.querySelector('.app').append(title, line)
  })
  await page.addStyleTag({
    content: `
 .app{height:100vh;min-height:0;background:#101e18;overflow:hidden;position:relative;color:#f8f9f4;--trace-mid:#97cfac;--trace-deep:#488d68;--trace-light:#c3f684}
 .wordmark{position:absolute;left:6%;top:11%;font-size:46px;gap:14px;letter-spacing:-2.2px}
 .wordmark svg{width:52px;height:46px;color:#c3f684}
 .trace{position:absolute;top:50%;right:-8%;width:59%;transform:translateY(-50%);color:#a6c6b3}
 .trace text{display:none}
 h1{position:absolute;top:31%;left:6%;font:550 87px/1.05 'Geist Variable';letter-spacing:-.055em}
 em{font:italic 1.17em/1 'Instrument Serif';color:#c3f684;letter-spacing:-.025em}
 p{position:absolute;bottom:13%;left:6%;font-size:26px;color:#c0d2c6;letter-spacing:-.02em}
 `,
  })
  await page.evaluate(() => globalThis.document.fonts.ready)
  await page.screenshot({ path: 'docs/brand/preview.png' })
  await page.setViewportSize({ width: 1600, height: 450 })
  await page.addStyleTag({
    content: `.wordmark{font-size:56px;top:13%}.wordmark svg{width:66px;height:54px}h1{font-size:75px;top:40%}h1 br{display:none}h1 em{margin-left:.22em}.trace{width:40%;right:-5%;transform:translateY(-49%) rotate(-11deg)}p{bottom:16%;font-size:31px}`,
  })
  await page.screenshot({ path: 'docs/brand/header.png' })
  await page.setViewportSize({ width: 256, height: 256 })
  await page.goto('http://127.0.0.1:4186/mark.svg')
  await page.screenshot({ path: 'extensions/vscode/icon.png', omitBackground: true })
} finally {
  await browser.close()
  server.httpServer.close()
}
