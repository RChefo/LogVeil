import { test, expect } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'

test('inspect synthetic input, carry a strict sample and apply a local preset', async ({
  page,
}) => {
  await page.goto('/')
  await page.getByText('3 changed').waitFor()
  await page.getByRole('button', { name: 'Input', exact: true }).click()
  await expect(page.locator('.original')).toContainText('DEMO_PASSWORD')
  await page.getByRole('button', { name: 'Output', exact: true }).click()
  await expect(page.locator('.output')).not.toContainText('DEMO_PASSWORD')
  await page.getByLabel('Demo dataset').selectOption('Checkout')
  await page.getByRole('switch').click()
  await page.getByText('Edit example').click()
  await expect(page.getByLabel('Redacted JSON')).toContainText('order.created')
  await expect(page.getByRole('button', { name: 'strict' })).toHaveAttribute('aria-pressed', 'true')
  await page.setViewportSize({ width: 390, height: 844 })
  await page.getByLabel('JSON input').fill('{"requestBody":"DEMO"}')
  await page.getByRole('combobox', { name: 'Preset', exact: true }).selectOption('rest-api')
  await page.getByRole('button', { name: /^output$/i }).click()
  await expect(page.getByLabel('Redacted JSON')).toContainText('[REDACTED]')
  await expect(page.getByLabel('Redacted JSON')).not.toContainText('DEMO')
  await page.getByText('Reset', { exact: true }).click()
  await expect(page.getByLabel('JSON input')).toBeVisible()
  await expect(page.getByRole('combobox', { name: 'Preset', exact: true })).toHaveValue('')
})
test('read local commands, search docs and compare nested measurements', async ({ page }) => {
  await page.goto('/')
  await page.getByText('3 changed').waitFor()
  for (const [sdk, expected] of Object.entries({
    CLI: 'cargo install',
    Rust: '-p logveil-core',
    'Node.js': 'npm run build:sdk',
    Python: './packages/python',
    Go: 'go -C',
    Java: 'mvn -f',
    WebAssembly: 'build:wasm',
  })) {
    await page.getByRole('button', { name: sdk, exact: true }).click()
    await expect(page.locator('.sdk-body')).toContainText(expected)
    await page.getByRole('button', { name: 'Preview result' }).click()
    const result = page.locator('.sdk-result code')
    await expect(result).toContainText('[REDACTED]')
    await expect(result).not.toContainText('DEMO')
    if (sdk === 'CLI') expect((await result.innerText()).split('\n')).toHaveLength(3)
    if (sdk === 'Java' || sdk === 'Go') await expect(result).toContainText('"id":1')
    if (sdk === 'Node.js' || sdk === 'Python') await expect(result).toContainText('"status":200')
    await page.getByRole('button', { name: 'Hide result' }).click()
  }
  await page.getByText('Read docs').click()
  const original = page.viewportSize()
  await page.setViewportSize({ width: 820, height: 1060 })
  const topics = page.locator('.topics')
  await expect(topics).toBeVisible()
  expect(await topics.evaluate((el) => el.scrollWidth <= el.clientWidth)).toBe(true)
  await page.setViewportSize(original)
  const input = page.getByLabel('Search documentation')
  await input.fill('unknown-alias-not-in-docs')
  await expect(page.getByText('No matching topics')).toBeVisible()
  await input.fill('OpenTelemetry')
  await page.getByRole('link', { name: 'Integrations', exact: true }).click()
  await page.getByRole('button', { name: 'Docker', exact: true }).click()
  await expect(page.getByRole('heading', { name: 'Docker' })).toBeFocused()
  await page.getByText('Benchmarks', { exact: true }).click()
  await page.getByRole('button', { name: /nested/i }).click()
  await expect(page.locator('.bench pre')).toContainText('nested 1000000')
  await expect(page.locator('.axis i')).toHaveCount(24)
  await expect(page.locator('.plots .eyebrow')).toHaveText(['v0.1.0-rc.3', 'v0.1.0-rc.4'])
})
test('all documentation topics render accessibly', async ({ page }) => {
  test.setTimeout(150000)
  await page.goto('/#/docs')
  await page.locator('.topics a').first().waitFor()
  const links = await page.locator('.topics a').evaluateAll((links) => links.map((a) => a.hash))
  expect(links).toHaveLength(10)
  for (const link of links) {
    await page.goto('/' + link)
    await page.locator('.topics [aria-current][href="' + link + '"]').waitFor()
    const scan = await new AxeBuilder({ page }).analyze()
    expect
      .soft(
        scan.violations.map((v) => [v.id, v.nodes[0].target]),
        link,
      )
      .toEqual([])
  }
})
