import { readFileSync } from 'node:fs'
import test from 'node:test'
import assert from 'node:assert/strict'
import { createRedactor, LogVeilError } from '@rchefo/logveil'

test('matches Rust fixtures', () => {
  for (const { options, input, output } of JSON.parse(readFileSync('tests/cases.json', 'utf8'))) {
    const redact = createRedactor(options)
    assert.deepEqual(redact(input), output)
    assert.deepEqual(JSON.parse(redact.json(JSON.stringify(input))), output)
  }
})

test('strict SDK with frozen source and nested arrays', () => {
  const redact = createRedactor({ mode: 'strict', fields: ['email', 'password', 'token'] })
  const source = Object.freeze({
    user: 'RChefo',
    password: 'DEMO',
    items: [{ email: 'demo@example.invalid' }],
  })
  const result = redact(source)
  assert.deepEqual(result, {
    user: 'RChefo',
    password: '[REDACTED]',
    items: [{ email: '[REDACTED]' }],
  })
  assert.equal(source.items[0].email, 'demo@example.invalid')
  assert.deepEqual(redact(result), result)
  assert.notEqual(result.items, source.items)
})

test('Unicode, raw JSON and safe special names', () => {
  const redact = createRedactor({ rules: [{ field: 'اسم', action: { type: 'remove' } }] })
  assert.equal(redact.json('{"اسم":"عربي","ip":"DEMO"}'), '{"ip":"[REDACTED]"}')
  const input = JSON.parse('{"__proto__":{"password":1},"constructor":123}')
  assert.equal(redact(input).__proto__.password, '[REDACTED]')
})

test('rejections never echo data or invoke getters', () => {
  const redact = createRedactor()
  let invoked = false
  const cyclic = {}
  cyclic.self = cyclic
  for (const value of [
    cyclic,
    {
      get password() {
        invoked = true
        throw Error('DEMO')
      },
    },
    { key: undefined },
    [Infinity],
    [1n],
    new Date(),
    Array(4),
    null,
  ]) {
    assert.throws(
      () => redact(value),
      (e) => e instanceof LogVeilError && !String(e.stack).includes('DEMO') && e.code === 'RECORD',
    )
  }
  assert.equal(invoked, false)
  assert.throws(() => redact.json('{"DEMO"'), { code: 'RECORD' })
  assert.throws(() => createRedactor({ mode: 'DEMO' }), {
    code: 'CONFIG',
    message: 'Invalid redaction configuration',
  })
  assert.throws(() => createRedactor({ mode: 'custom' }), { code: 'CONFIG' })
  assert.throws(() => createRedactor({ limits: { max_record_size: 3 } })({ a: 1 }), {
    code: 'RECORD',
  })
})
