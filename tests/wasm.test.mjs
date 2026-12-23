import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
import test from 'node:test'
import { Engine, initSync } from '../apps/web/src/engine/logveil.js'
import { createRedactor } from '@rchefo/logveil'

initSync({ module: readFileSync('apps/web/src/engine/logveil_bg.wasm') })

test('compiled wasm, native SDK and Rust vectors agree', () => {
  for (const { options, input, output } of JSON.parse(readFileSync('tests/cases.json', 'utf8'))) {
    const engine = new Engine(JSON.stringify({ redaction: options }))
    const raw = JSON.stringify(input)
    const clean = engine.redact(raw)
    assert.equal(clean, createRedactor(options).json(raw))
    assert.deepEqual(JSON.parse(clean), output)
    assert.ok(engine.matched > 0 && engine.changed > 0)
    assert.equal(engine.redact(clean), clean)
    assert.equal(engine.changed, 0)
    engine.free()
  }
})
test('wasm errors are safe and reset counters', () => {
  const engine = new Engine('{}')
  engine.redact('{"token":1}')
  assert.equal(engine.changed, 1)
  for (const input of ['{"DEMO"', '['.repeat(5000), 'a'.repeat(1048577), '{"x":1,"x":2}']) {
    assert.throws(
      () => engine.redact(input),
      (err) => !String(err).includes('DEMO'),
    )
    assert.equal(engine.matched + engine.changed + engine.removed, 0)
  }
  assert.throws(
    () => new Engine('{"DEMO":true}'),
    (err) => !String(err).includes('DEMO'),
  )
  engine.free()
})
