import { createRedactor } from '@rchefo/logveil'
import { Engine, initSync } from '@rchefo/logveil-wasm'
import { readFileSync } from 'node:fs'
import assert from 'node:assert/strict'
const native = createRedactor({ mode: 'strict' })
const url = new URL(import.meta.resolve('@rchefo/logveil-wasm/module.wasm'))
initSync({ module: readFileSync(url) })
const engine = new Engine('{"redaction":{"mode":"strict"}}')
try {
  const sample = '{"token":"DEMO","id":9007199254740993}'
  assert.equal(native.json(sample), '{"token":"[REDACTED]","id":9007199254740993}')
  assert.equal(native.json(sample), engine.redact(sample))
  assert.throws(
    () => native.json('{"DEMO"'),
    (e) => !String(e).includes('DEMO'),
  )
  assert.throws(
    () => engine.redact('{"DEMO"'),
    (e) => !String(e).includes('DEMO'),
  )
} finally {
  engine.free()
}
