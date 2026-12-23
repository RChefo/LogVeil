import assert from 'node:assert/strict'
import { chromium } from 'playwright'
const origin = process.argv[2]
if (new URL(origin).hostname !== '127.0.0.1') throw Error('Expected a local server')
const browser = await chromium.launch()
try {
  const page = await browser.newPage({ viewport: { width: 1280, height: 800 } })
  const failures = []
  await page.route('**/*', (route) => {
    if (new URL(route.request().url()).origin !== origin) {
      failures.push('Unexpected connection')
      return route.abort()
    }
    return route.continue()
  })
  page.on('pageerror', () => failures.push('Unexpected page error'))
  await page.goto(origin)
  await page.getByText('3 changed').waitFor()
  await page.getByText('Edit example').click()
  await page.getByLabel('JSON input').waitFor()
  await page.context().setOffline(true)
  await page.getByLabel('JSON input').fill('{"password":"DEMO","id":2}')
  await page.getByText('1 changed').waitFor()
  assert.deepEqual(JSON.parse(await page.getByLabel('Redacted JSON').textContent()), {
    password: '[REDACTED]',
    id: 2,
  })
  await page.getByRole('link', { name: 'Docs', exact: true }).click()
  await page.getByLabel('Search documentation').fill('Spring')
  await page.getByRole('link', { name: 'Go, Java and Spring' }).click()
  await page.getByRole('heading', { name: 'Spring Boot', exact: true }).waitFor()
  assert.deepEqual(failures, [])
} finally {
  await browser.close()
}
