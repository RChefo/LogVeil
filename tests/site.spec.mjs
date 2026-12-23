import { test, expect } from '@playwright/test'
import AxeBuilder from '@axe-core/playwright'

for (const route of ['home', 'playground', 'docs', 'benchmarks']) {
  test('accessible ' + route, async ({ page }) => {
    for (const mode of ['light', 'dark']) {
      await page.emulateMedia({ colorScheme: mode, reducedMotion: 'reduce' })
      await page.goto('/#/' + route)
      await page.reload()
      if (route === 'home' || route === 'playground') await page.getByText('3 changed').waitFor()
      if (route === 'playground') await page.getByText('Rules (0)').click()
      await page.evaluate(() => globalThis.document.fonts.ready)
      const scan = await new AxeBuilder({ page }).analyze()
      expect
        .soft(
          scan.violations.map((v) => [
            mode,
            v.id,
            v.nodes.map((n) => [n.target, n.failureSummary]).slice(0, 2),
          ]),
        )
        .toEqual([])
    }
  })
}
test('keyboard controls and interactive example', async ({ page }) => {
  await page.goto('/')
  await page.getByText('Skip to content').waitFor({state:'attached'})
  await page.keyboard.press('Tab')
  await expect(page.getByText('Skip to content')).toBeFocused()
  await page.keyboard.press('Enter')
  await expect(page.locator('main')).toBeFocused()
  await page.getByText('3 changed').waitFor()
  await page.getByRole('switch').focus()
  await page.keyboard.press('Space')
  await expect(page.locator('.output')).not.toContainText('example.invalid')
  await page.getByLabel('Demo dataset').selectOption('Checkout')
  await expect(page.locator('.output')).toContainText('order.created')
  await page.getByLabel('Switch theme').click()
  await expect(page.locator('.app')).toHaveClass(/dark/)
  await page.getByText('Read docs').click()
  await page.getByRole('link', { name: 'Fields and paths' }).click()
  await expect(page.getByRole('heading', { name: 'Fields and paths' })).toBeVisible()
})
test('mobile navigation and no page overflow', async ({ page }) => {
  for (const width of [320, 390, 768, 900, 1280]) {
    await page.setViewportSize({ width, height: 844 })
    for (const route of ['home', 'playground', 'docs', 'benchmarks']) {
      await page.goto('/#/' + route)
      if (route === 'playground') await page.getByText('Rules (0)').click()
      await page.waitForTimeout(160)
      expect
        .soft(
          await page.evaluate(() => globalThis.document.documentElement.scrollWidth),
          route + ' at ' + width,
        )
        .toBeLessThanOrEqual(width)
    }
    if (width < 850) {
      await page.getByLabel('Toggle navigation').click()
      await page.getByRole('link', { name: 'Overview' }).click()
      await expect(page.getByRole('heading', { level: 1 })).toContainText('Keep the logs')
    }
  }
})
