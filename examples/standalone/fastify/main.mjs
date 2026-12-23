import assert from 'node:assert/strict'
import { createRedactor } from '@rchefo/logveil'
import Fastify from 'fastify'
const redact = createRedactor({ mode: 'strict' })

const events = []
function capture(req) {
  try {
    events.push(redact({ method: req.method, authorization: req.headers.authorization ?? null }))
  } catch {
    // Drop invalid events without logging request data.
  }
}
const app = Fastify({ logger: false })
app.addHook('onRequest', async (req) => capture(req))
app.get('/', async () => 'ok')
try {
  const response = await app.inject({ method: 'GET', url: '/', headers: { authorization: 'DEMO' } })
  assert.equal(response.statusCode, 200)
} finally {
  await app.close()
}
assert.deepEqual(events, [{ method: 'GET', authorization: '[REDACTED]' }])
