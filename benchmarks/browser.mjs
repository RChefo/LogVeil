import { chromium } from 'playwright'
import { readFileSync } from 'node:fs'
import { createServer } from 'vite'
const server = await createServer({
  root: 'apps/web',
  logLevel: 'error',
  server: { host: '127.0.0.1', port: 4189, strictPort: true },
})
await server.listen()
const browser = await chromium.launch({ channel: process.env.CI ? undefined : 'chrome' })
try {
  const page = await browser.newPage()
  await page.goto('http://127.0.0.1:4189/')
  await page.getByText('3 changed').waitFor()
  for (const dataset of ['flat', 'nested']) {
    const input = readFileSync('benchmarks/' + dataset + '.json', 'utf8').trim()
    const result = await page.evaluate(async (raw) => {
      const { Engine, default: init } = await import('/src/engine/logveil.js')
      await init()
      const engine = new Engine('{}')
      const count = 100000
      for (let i = 0; i < 5000; i++) engine.redact(raw)
      const times = []
      for (let r = 0; r < 3; r++) {
        const start = performance.now()
        for (let i = 0; i < count; i++) engine.redact(raw)
        times.push(performance.now() - start)
      }
      if (!engine.changed) throw new Error('Expected a change')
      engine.free()
      const ms = times.sort((a, b) => a - b)[1]
      return {
        count,
        ns_per_call: Math.round((ms * 1e6) / count),
        records_s: Math.round((count * 1000) / ms),
      }
    }, input)
    console.log(JSON.stringify({ browser: browser.version(), dataset, ...result }))
  }
} finally {
  await browser.close()
  await server.close()
}
