import { readFileSync } from 'node:fs'
import { createRedactor } from '@rchefo/logveil'

const raw = readFileSync('benchmarks/flat.json', 'utf8').trim()
const event = JSON.parse(raw)
const redact = createRedactor()
const count = 100000
function bench(label, run) {
  for (let i = 0; i < 5000; i++) run()
  const times = []
  for (let repeat = 0; repeat < 3; repeat++) {
    const start = performance.now()
    for (let i = 0; i < count; i++) run()
    times.push(performance.now() - start)
  }
  const ms = times.sort((a, b) => a - b)[1]
  console.log(
    JSON.stringify({
      label,
      count,
      ns_per_call: Math.round((ms * 1e6) / count),
      records_s: Math.round((count * 1000) / ms),
    }),
  )
}
bench('node-json', () => redact.json(raw))
bench('node-object', () => redact(event))
if (process.argv.includes('--wasm')) {
  const { initSync, Engine } = await import('../apps/web/src/engine/logveil.js')
  initSync({ module: readFileSync('apps/web/src/engine/logveil_bg.wasm') })
  const engine = new Engine('{}')
  bench('wasm-in-node', () => engine.redact(raw))
  engine.free()
}
