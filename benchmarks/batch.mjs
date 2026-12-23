import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import { createRedactor } from '@rchefo/logveil'
const raw = readFileSync('benchmarks/flat.json', 'utf8').trim()
const redact = createRedactor()
for (const width of [1, 16, 128]) {
  const input = Array(width).fill(raw)
  const expected = Array(width).fill(redact.json(raw))
  const calls = 128000 / width
  for (const [name, run] of [
    ['map', () => input.map(redact.json)],
    ['batch', () => redact.batchJson(input).output],
  ]) {
    assert.deepEqual(run(), expected)
    for (let i = 0; i < Math.ceil(5000 / width); i++) run()
    const rates = []
    for (let sample = 0; sample < 5; sample++) {
      const start = performance.now()
      for (let i = 0; i < calls; i++) run()
      rates.push(Math.round((calls * width * 1000) / (performance.now() - start)))
    }
    console.log(
      JSON.stringify({ name, width, calls, rates, median: [...rates].sort((a, b) => a - b)[2] }),
    )
  }
}
