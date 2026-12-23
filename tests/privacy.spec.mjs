import { test, expect } from '@playwright/test'

test('playground remains usable offline and forgets edits after reload', async ({
  page,
  context,
}) => {
  const messages = []
  const outbound = []
  page.on('console', (msg) => messages.push(msg.text()))
  page.on('pageerror', (error) => messages.push(error.message))
  page.on('request', (request) => outbound.push(request.url()))
  await page.goto('/#/playground')
  await page.getByText('3 changed').waitFor()
  expect(outbound.every((url) => new URL(url).hostname === '127.0.0.1')).toBe(true)
  await context.setOffline(true)
  await page.getByLabel('JSON input').fill('{"secretField":"DEMO_PRIVATE","id":2}')
  await page.getByRole('button', { name: 'custom', exact: true }).click()
  await expect(page.getByLabel('Download output')).toBeDisabled()
  await page.getByLabel('Selector').fill('secretField')
  await page.getByRole('combobox', { name: 'Action', exact: true }).selectOption('replace')
  await page.getByLabel('Replacement').fill('hidden')
  await page.getByText('Add rule').click()
  await expect(page.getByLabel('Redacted JSON')).toContainText('hidden')
  await expect(page.getByLabel('Redacted JSON')).not.toContainText('DEMO_PRIVATE')
  await page.getByLabel('JSON input').fill('{"secretField":"DEMO_PRIVATE","id":2,"id":3}')
  await expect(page.getByText(/Record rejected/)).toBeVisible()
  await expect(page.getByLabel('Copy output')).toBeDisabled()
  expect(messages.join('')).not.toContain('DEMO_PRIVATE')
  expect(outbound.join('')).not.toContain('DEMO_PRIVATE')
  await context.setOffline(false)
  await page.reload()
  await page.getByText('3 changed').waitFor()
  await expect(page.getByLabel('JSON input')).not.toContainText('DEMO_PRIVATE')
})
test('engine load failure has no raw fallback', async ({ page }) => {
  await page.route('**/*.wasm', (route) => route.abort())
  await page.goto('/#/playground')
  await expect(page.getByRole('alert')).toContainText('Local engine unavailable')
  await expect(page.getByLabel('Download output')).toBeDisabled()
  await expect(page.getByLabel('Redacted JSON')).not.toContainText('DEMO')
})
