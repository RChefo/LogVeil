import assert from 'node:assert/strict'
import { createRedactor } from '@rchefo/logveil'

const redact = createRedactor({ mode: 'strict' })
const events = [
  { id: 1, token: 'DEMO' },
  { id: 2, token: 'DEMO' },
]
const records = []
for await (const clean of redact.stream(events)) records.push(clean)
assert.deepEqual(records, [
  { id: 1, token: '[REDACTED]' },
  { id: 2, token: '[REDACTED]' },
])
assert.equal(events[0].token, 'DEMO')
