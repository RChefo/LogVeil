import { test, expect } from '@playwright/test'
import { readFileSync } from 'node:fs'
const lab = async (page) => {
  await page.goto('/#/playground')
  await expect(page.getByText('3 changed')).toBeVisible()
}
test('local WASM, profiles, formatting and fail-closed outputs', async ({ page }) => {
  const errors = []
  page.on('pageerror', (e) => errors.push(e.name))
  await lab(page)
  const requests = []
  page.on('request', (req) => requests.push(req.url()))
  const output = page.getByLabel('Redacted JSON')
  const input = page.getByLabel('JSON input')
  await expect(output).toContainText('d***@example.invalid')
  await expect(output.locator('.changed')).toHaveCount(3)
  await page.getByRole('button', { name: 'strict' }).click()
  await expect(output).not.toContainText('@example.invalid')
  await input.fill('{"password":"DEMO"')
  await expect(page.getByText(/Record rejected/)).toBeVisible()
  await expect(output).not.toContainText('REDACTED')
  await expect(page.getByLabel('Copy output')).toBeDisabled()
  await expect(page.getByLabel('Download output')).toBeDisabled()
  await input.fill('{"token":1,"id":9007199254740993}')
  await page.getByText('Format', { exact: true }).click()
  await expect(output).toContainText('9007199254740993')
  await expect(input.locator('.cm-line')).toHaveCount(4)
  await page.getByLabel('Clear input').click()
  await expect(page.getByText('Waiting for JSON')).toBeVisible()
  await page.getByText('Reset', { exact: true }).click()
  await expect(page.getByText('3 changed')).toBeVisible()
  expect(requests).toEqual([])
  expect(errors).toEqual([])
  expect(await page.evaluate(() => [localStorage.length, sessionStorage.length])).toEqual([0, 0])
})
test('edit rules, copy and save only redacted data', async ({ page, context, browserName }) => {
  // Use the real clipboard only on a disposable desktop.
  if (process.env.LOGVEIL_PRIVATE_DESKTOP !== '1') {
    await page.addInitScript(() => {
      let contents
      Object.defineProperty(navigator, 'clipboard', {
        value: {
          writeText: async (value) => {
            contents = value
          },
          readText: async () => contents,
        },
      })
    })
  } else if (browserName === 'chromium')
    await context.grantPermissions(['clipboard-read', 'clipboard-write'])
  await lab(page)
  await page.getByText('Rules (0)').click()
  await page.getByLabel('Selector').fill('name')
  await page.getByRole('combobox', { name: 'Action', exact: true }).selectOption('remove')
  await page.getByText('Add rule').click()
  await expect(page.getByText('1 removed')).toBeVisible()
  // Observe the actual write only after the platform accepts it. Do not paste
  // the user's system clipboard into the page on engines without read permission.
  await page.evaluate(() => {
    const write = navigator.clipboard.writeText.bind(navigator.clipboard)
    navigator.clipboard.writeText = async (value) => {
      await write(value)
      globalThis.copiedOutput = value
    }
  })
  await page.getByLabel('Copy output').click()
  await expect(page.getByText('Copied', { exact: true })).toBeVisible()
  const text = await page.evaluate(() => globalThis.copiedOutput)
  expect(text).toEqual(
    JSON.stringify(JSON.parse(await page.getByLabel('Redacted JSON').textContent()), null, 2),
  )
  if (browserName === 'chromium') {
    expect(
      (await page.evaluate(() => navigator.clipboard.readText())).replaceAll('\r\n', '\n'),
    ).toEqual(text)
  }
  expect(JSON.parse(text).user.name).toBeUndefined()
  expect(text).not.toContain('DEMO')
  const event = page.waitForEvent('download')
  await page.getByLabel('Download output').click()
  const download = await event
  expect(readFileSync(await download.path(), 'utf8')).toEqual(text.replaceAll('\r\n', '\n') + '\n')
  await page.getByLabel('Remove rule 1').click()
  await page.getByRole('combobox', { name: 'Example', exact: true }).selectOption('Arabic text')
  await expect(page.getByLabel('Redacted JSON')).toContainText('مصر')
})
