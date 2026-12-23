import { test } from 'node:test'
import assert from 'node:assert/strict'
import { spawnSync } from 'node:child_process'
import { rmSync, mkdtempSync, readFileSync, writeFileSync, existsSync } from 'node:fs'
import { join, resolve } from 'node:path'
import { tmpdir } from 'node:os'
const program = resolve(process.env.LOGVEIL_ACTION ?? 'integrations/action', 'run.mjs')
function exercise(text, options = {}, setup = () => {}) {
  const root = mkdtempSync(join(tmpdir(), 'lv-action-'))
  try {
    writeFileSync(join(root, 'input'), text)
    setup(root)
    const r = spawnSync(process.execPath, [program], {
      cwd: root,
      encoding: 'utf8',
      env: {
        GITHUB_WORKSPACE: root,
        GITHUB_OUTPUT: join(root, 'stats'),
        LOGVEIL_INPUT: 'input',
        LOGVEIL_OUTPUT: 'result',
        ...options,
      },
    })
    assert.doesNotMatch(r.stdout + r.stderr, /DEMO/)
    assert.equal(readFileSync(join(root, 'input'), 'utf8'), text)
    return {
      status: r.status,
      stats: existsSync(join(root, 'stats')) ? readFileSync(join(root, 'stats'), 'utf8') : null,
      data: existsSync(join(root, 'result')) ? readFileSync(join(root, 'result'), 'utf8') : null,
    }
  } finally {
    rmSync(root, { recursive: true, force: true })
  }
}
test('file action validates strict JSON and supports explicit config', () => {
  const data = '{"token":"DEMO","id":9007199254740993}\r\n'.repeat(10000)
  const r = exercise(data)
  assert.equal(r.status, 0)
  assert.equal(r.stats, 'records=10000\nchanged=10000\n')
  assert.equal(r.data, '{"token":"[REDACTED]","id":9007199254740993}\n'.repeat(10000))
  const custom = exercise(
    '{\n"badge":"DEMO","id":3}',
    { LOGVEIL_FORMAT: 'json', LOGVEIL_CONFIG: 'local.json' },
    (root) => writeFileSync(join(root, 'local.json'), '{"redaction":{"fields":["badge"]}}'),
  )
  assert.equal(custom.data, '{"badge":"[REDACTED]","id":3}\n')
})
test('action rejects bad records, unsafe output locations and unsafe settings', () => {
  for (const options of [
    { LOGVEIL_OUTPUT: 'input' },
    { LOGVEIL_OUTPUT: '../escape' },
    { LOGVEIL_PROFILE: 'custom' },
    { LOGVEIL_CONFIG: 'missing' },
  ]) {
    const r = exercise('{"token":"DEMO"}', options)
    assert.equal(r.status, 1)
    assert.equal(r.stats, null)
  }
  const r = exercise('{"token":"DEMO"}\n{"DEMO":')
  assert.equal(r.status, 1)
  assert.equal(r.stats, null)
  assert.equal(r.data, '{"token":"[REDACTED]"}\n')
})
