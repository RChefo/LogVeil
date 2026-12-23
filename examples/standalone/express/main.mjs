import assert from 'node:assert/strict'
import { createRedactor } from '@rchefo/logveil'
import express from 'express'
import request from 'supertest'
const redact = createRedactor({ mode: 'strict' })

const events = []
function capture(req) {
  try {
    events.push(redact({ method: req.method, authorization: req.headers.authorization ?? null }))
  } catch {
    // Drop invalid events without logging request data.
  }
}
const app = express()
app.use((req, _res, next) => {
  capture(req)
  next()
})
app.get('/', (_req, res) => res.send('ok'))
await request(app).get('/').set('Authorization', 'DEMO').expect(200)
assert.deepEqual(events, [{ method: 'GET', authorization: '[REDACTED]' }])
