import assert from 'node:assert/strict'
import { test } from 'node:test'
import { createRedactor } from '@rchefo/logveil'
import { initSync, Engine } from '../apps/web/src/engine/logveil.js'
import { readFileSync } from 'node:fs'
initSync({ module: readFileSync('apps/web/src/engine/logveil_bg.wasm') })
test('report counts and sizes agree in native and browser modules', () => {
  const raw = JSON.stringify({ رقم: 'خاص', password: 'DEMO', email: 'demo@example.invalid' })
  const r = createRedactor()
  const result = r.report(raw)
  const engine = new Engine('{}')
  try {
    assert.equal(result.output, engine.redact(raw))
    assert.deepEqual(result.stats, {
      records: 1,
      inputBytes: Buffer.byteLength(raw),
      outputBytes: Buffer.byteLength(result.output),
      matched: 2,
      changed: 2,
      removed: 0,
    })
    assert.equal(engine.input_bytes, result.stats.inputBytes)
    assert.equal(engine.output_bytes, result.stats.outputBytes)
    assert.throws(() => engine.redact('DEMO'))
    assert.equal(engine.output_bytes + engine.input_bytes, 0)
    assert.deepEqual(r.batchJson([raw, raw]).output, [result.output, result.output])
    assert.equal(r.batchJson([raw, raw]).stats.changed, 4)
  } finally {
    engine.free()
  }
})
test('batch bounds stop input early and failure does not expose iterator errors', async () => {
  const r = createRedactor({ mode: 'strict' })
  let read = 0
  function* rows() {
    for (let i = 0; i < 5; i++) {
      read++
      yield { id: i, token: 'DEMO' }
    }
  }
  assert.deepEqual(
    r.batch(rows()).map((r) => r.id),
    [0, 1, 2, 3, 4],
  )
  read = 0
  assert.throws(() => r.batch(rows(), { maxRecords: 2 }), { code: 'RECORD' })
  assert.equal(read, 3)
  assert.throws(() => r.batchJson(['{"token":1}'], { maxBytes: 11 }), { code: 'RECORD' })
  assert.throws(() => r.batchJson(['{}', '{"DEMO"']), { code: 'RECORD' })
  read = 0
  const s = r.stream(rows())
  assert.deepEqual((await s.next()).value, { id: 0, token: '[REDACTED]' })
  assert.equal(read, 1)
  await s.return()
  async function* broken() {
    yield { token: 'DEMO' }
    throw Error('DEMO')
  }
  const failing = r.stream(broken())
  await failing.next()
  await assert.rejects(failing.next(), { code: 'RECORD', message: 'Record rejected by LogVeil' })
})

test('maximum container depth agrees across WebAssembly and Node', () => {
  const limits = { max_depth: 96 }
  const engine = new Engine(JSON.stringify({ limits }))
  const node = createRedactor({ limits })
  const raw = '{"e":'.repeat(95) + '{"token":"DEMO"}' + '}'.repeat(95)
  try {
    assert.equal(engine.redact(raw), node.json(raw))
    assert.doesNotMatch(engine.redact(raw), /DEMO/)
    const tooDeep = '[' + raw + ']'
    assert.throws(() => engine.redact(tooDeep))
    assert.throws(() => node.json(tooDeep), { code: 'RECORD' })
  } finally {
    engine.free()
  }
})

test('raw bridges reject lone surrogates without losing valid non-BMP or replacement characters', () => {
  const node = createRedactor()
  const engine = new Engine('{}')
  try {
    for (const surrogate of ['\ud800', '\udfff']) {
      const raw = '{"value":"DEMO' + surrogate + '"}'
      for (const fn of [
        () => node.json(raw),
        () => node.report(raw),
        () => node.batchJson([raw]),
        () => engine.redact(raw),
      ]) {
        assert.throws(fn, (e) => !String(e).includes('DEMO'))
      }
      assert.equal(engine.output_bytes, 0)
      assert.throws(() => new Engine(raw), /Invalid configuration/)
    }
    const valid = JSON.stringify({ title: 'اختبار 🔍 �' })
    assert.equal(node.json(valid), valid)
    assert.equal(engine.redact(valid), valid)
  } finally {
    engine.free()
  }
})
