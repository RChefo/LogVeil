import { test, expect } from '@playwright/test'

test.beforeEach(async ({ page }) => {
  await page.addInitScript(() => {
    Object.defineProperty(navigator, 'clipboard', {
      value: {
        writeText: async (text) => {
          globalThis.lastCopy = text
        },
      },
    })
  })
})

async function copies(snippets, page) {
  for (const snippet of await snippets.all()) {
    const value = await snippet.locator('code').textContent()
    expect(value.trim()).not.toEqual('')
    await page.evaluate(() => {
      globalThis.lastCopy = undefined
    })
    await snippet.locator('.copy').click()
    await expect.poll(() => page.evaluate(() => globalThis.lastCopy)).toEqual(value)
  }
}

test('documentation links, jump targets, snippets and all SDK previews', async ({ page }) => {
  test.setTimeout(180000)
  const errors = []
  page.on('pageerror', (error) => errors.push(error.name))
  await page.setViewportSize({ width: 1440, height: 930 })
  await page.goto('/#/docs')
  await page.locator('.topics a').first().waitFor()
  const topics = await page.locator('.topics a').evaluateAll((nodes) => nodes.map((a) => a.hash))
  const targets = new Set(['#/home', '#/docs', '#/playground', '#/benchmarks', ...topics])
  for (const hash of targets) {
    await page.goto('/' + hash)
    if (topics.includes(hash)) {
      await page.locator('.topics [aria-current][href="' + hash + '"]').waitFor()
      await copies(page.locator('article section .snippet'), page)
      const jumps = await page.locator('aside button').all()
      expect(jumps.length).toBeGreaterThan(0)
      for (const [i, jump] of jumps.entries()) {
        await jump.click()
        await expect(page.locator('#part-' + i)).toBeFocused()
      }
      await page.setViewportSize({ width: 390, height: 844 })
      const menu = page.getByLabel('On this page')
      for (const i of jumps.keys()) {
        await menu.selectOption(String(i))
        await expect(page.locator('#part-' + i)).toBeFocused()
      }
      await page.setViewportSize({ width: 1440, height: 930 })
    }
    if (hash === '#/docs/integrations') {
      const commands = page.locator('article')
      await expect(commands).toContainText('docker pull ghcr.io/rchefo/logveil:0.1.0-rc.4')
      await expect(commands).toContainText('docker load -i logveil-amd64.tar')
      await expect(commands).toContainText('code --install-extension ./logveil-0.1.0-rc.4.vsix')
    }
    if (hash === '#/playground') await page.getByText('3 changed').waitFor()
    if (hash === '#/benchmarks') {
      await expect(page.locator('.plots strong')).toHaveText(['1,426,716', '1,431,754'])
      await copies(page.locator('.bench .snippet'), page)
      await page.getByRole('button', { name: /nested/i }).click()
      await expect(page.locator('.plots strong')).toHaveText(['595,108', '598,059'])
      await copies(page.locator('.bench .snippet'), page)
    }
    if (hash === '#/home') {
      await page.getByText('3 changed').waitFor()
      await page.getByLabel('Copy output').click()
      const copied = await page.evaluate(() => globalThis.lastCopy)
      expect(copied).toContain('[REDACTED]')
      expect(copied).not.toContain('DEMO_PASSWORD')
    }
    const links = await page
      .locator('a')
      .evaluateAll((nodes) => nodes.map((a) => a.getAttribute('href')))
    const release = 'https://github.com/RChefo/LogVeil/releases/tag/v0.1.0-rc.4'
    const guide = 'https://github.com/RChefo/LogVeil/blob/main/INSTALL.md'
    expect(links).toContain(release)
    if (['#/home', '#/docs', '#/docs/start', '#/docs/sdk', '#/docs/integrations'].includes(hash)) {
      expect(links).toContain(guide)
    }
    for (const href of links) {
      if (href === release || href === guide) continue
      expect(
        targets.has(href) || /^#\/playground\/[^/]+\/(standard|strict)$/.test(href),
        href,
      ).toBeTruthy()
    }
  }
  await page.goto('/#/docs/sdk')
  const tabs = page.getByRole('group', { name: 'Select SDK' }).locator('button')
  await tabs.first().waitFor()
  for (const tab of await tabs.all()) {
    await tab.click()
    await expect(tab).toHaveAttribute('aria-pressed', 'true')
    await page.getByText('Preview result', { exact: true }).click()
    await expect(page.locator('.sdk-result code')).toContainText('[REDACTED]')
    await copies(
      page
        .locator('.article .snippet')
        .filter({ has: page.locator('[aria-label="Copy setup"],[aria-label="Copy example"]') }),
      page,
    )
    await copies(page.locator('.sdk-result .snippet'), page)
    await page.getByText('Hide result', { exact: true }).click()
    await expect(page.locator('.sdk-result')).toHaveCount(0)
  }
  expect(errors).toEqual([])
})

test('no page overflow at common sizes or theme transitions', async ({ page }) => {
  test.setTimeout(120000)
  await page.goto('/#/docs')
  await page.locator('.topics a').first().waitFor()
  const topics = await page.locator('.topics a').evaluateAll((nodes) => nodes.map((a) => a.hash))
  for (const hash of ['#/home', '#/benchmarks', '#/playground', ...topics]) {
    await page.goto('/' + hash)
    if (topics.includes(hash))
      await page.locator('.topics [aria-current][href="' + hash + '"]').waitFor()
    if (hash === '#/playground' || hash === '#/home') await page.getByText('3 changed').waitFor()
    await page.evaluate(() => globalThis.document.fonts.ready)
    await page.getByLabel('Switch theme').click()
    for (const width of [320, 360, 390, 768, 820, 900, 1024, 1280, 1440]) {
      await page.setViewportSize({ width, height: 844 })
      await expect
        .poll(
          () =>
            page.evaluate(
              () => globalThis.document.documentElement.scrollWidth - globalThis.innerWidth,
            ),
          {
            message: hash + ' at ' + width,
          },
        )
        .toBeLessThanOrEqual(1)
    }
  }
})
