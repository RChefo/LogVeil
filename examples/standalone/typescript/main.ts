import assert from 'node:assert/strict'
import { createRedactor, type Options } from '@rchefo/logveil'

const policy = { mode: 'strict', fields: ['badge'] } satisfies Options
const redact = createRedactor(policy)
const { output, stats } = redact.batchJson(['{"badge":"DEMO","id":1}', '{"token":"DEMO"}'])
assert.equal(stats.changed, 2)
assert.deepEqual(
  output.map((text) => JSON.parse(text)),
  [{ badge: '[REDACTED]', id: 1 }, { token: '[REDACTED]' }],
)
