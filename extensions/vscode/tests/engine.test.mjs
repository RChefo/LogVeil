import { test } from 'node:test'
import assert from 'node:assert/strict'
import { mkdtemp, readFile } from 'node:fs/promises'
import { tmpdir } from 'node:os'
import { join } from 'node:path'
import { formatFor, redact, saveNew } from '../local.mjs'
test('bounded strict preview and precision', async () => {
  const r = await redact(
    '{"id":9007199254740993,"password":1}\r\n\n{"city":"مصر","password":2}',
    formatFor('test.jsonl', 'auto'),
    { mode: 'strict' },
  )
  assert.equal(
    r.output,
    '{"id":9007199254740993,"password":"[REDACTED]"}\n{"city":"مصر","password":"[REDACTED]"}',
  )
  assert.equal(r.stats.records, 2)
  assert.equal(r.stats.changed, 2)
  assert.equal(r.stats.bytes, Buffer.byteLength(r.output))
})
test('custom rules, malformed tails and bounds', async () => {
  const r = await redact('{"badge":"DEMO","id":1}', 'json', {
    mode: 'custom',
    rules: [{ field: 'badge', action: { type: 'remove' } }],
  })
  assert.equal(r.output, '{"id":1}')
  assert.equal(r.stats.removed, 1)
  for (const text of [
    '{}\n{"DEMO":',
    '{"a":0,"a":"DEMO"}',
    '{}\n'.repeat(4097),
    '{"x":"\udfff"}',
  ]) {
    await assert.rejects(
      redact(text, 'ndjson', { mode: 'strict' }),
      (err) => !String(err).includes('DEMO'),
    )
  }
  await assert.rejects(redact('{}', 'json', { mode: 'custom' }), /Invalid policy/)
})
test('exclusive local export does not overwrite', async () => {
  const file = join(await mkdtemp(join(tmpdir(), 'lv-editor-')), 'clean.json')
  await saveNew(file, '{"ok":1}')
  await assert.rejects(saveNew(file, '{}'), /Cannot create file/)
  assert.equal(await readFile(file, 'utf8'), '{"ok":1}\n')
})
