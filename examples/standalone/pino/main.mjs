import assert from 'node:assert/strict'
import { createRedactor } from '@rchefo/logveil'
import { PassThrough } from 'node:stream'
import pino from 'pino'
const redact = createRedactor({ mode: 'strict' })
const stream = new PassThrough()
const line = new Promise((resolve) => stream.once('data', resolve))
const logger = pino({ base: null, timestamp: false }, stream)
logger.info({ event: redact({ token: 'DEMO', id: 1 }) })
const text = (await line).toString()
assert.deepEqual(JSON.parse(text).event, { token: '[REDACTED]', id: 1 })
assert.doesNotMatch(text, /DEMO/)
