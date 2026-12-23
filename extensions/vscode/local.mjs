import { open, readFile } from 'node:fs/promises'
import { Engine, initSync } from './engine/logveil.js'
let initialized
const maxInput = 4 * 1024 * 1024
const maxOutput = 8 * 1024 * 1024

export function formatFor(file, setting) {
  if (setting === 'auto') return /\.(ndjson|jsonl)$/i.test(file) ? 'ndjson' : 'json'
  if (setting === 'json' || setting === 'ndjson') return setting
  throw Error('Unsupported format')
}

export async function redact(raw, format, options) {
  const start = performance.now()
  if (
    typeof raw !== 'string' ||
    !raw.trim() ||
    Buffer.byteLength(raw) > maxInput ||
    /[\ud800-\udfff]/u.test(raw)
  )
    throw Error('Select a valid UTF-8 event up to 4 MiB')
  try {
    initialized ??= readFile(new URL('./engine/logveil_bg.wasm', import.meta.url)).then((module) =>
      initSync({ module }),
    )
    await initialized
  } catch {
    initialized = undefined
    throw Error('Local engine unavailable')
  }
  let engine
  try {
    engine = new Engine(JSON.stringify({ redaction: options }))
  } catch {
    throw Error('Invalid policy')
  }
  try {
    const output = []
    const stats = { records: 0, matched: 0, changed: 0, removed: 0, bytes: 0, ms: 0 }
    if (!['json', 'ndjson'].includes(format)) throw Error()
    const lines = format === 'ndjson'
    let offset = 0
    while (offset < raw.length) {
      const end = lines ? raw.indexOf('\n', offset) : -1
      let text = raw.slice(offset, end < 0 ? undefined : end)
      offset = end < 0 ? raw.length : end + 1
      if (end >= 0 && text.endsWith('\r')) text = text.slice(0, -1)
      if (Buffer.byteLength(text) > 1048576) throw Error()
      if (lines && /^[\t\r ]*$/.test(text)) continue
      if (stats.records === 4096) throw Error()
      const safe = engine.redact(text)
      stats.bytes += engine.output_bytes + (stats.records ? 1 : 0)
      if (stats.bytes > maxOutput) throw Error()
      stats.records++
      stats.matched += engine.matched
      stats.changed += engine.changed
      stats.removed += engine.removed
      output.push(safe)
    }
    if (!stats.records) throw Error()
    stats.ms = Number((performance.now() - start).toFixed(2))
    return { output: output.join('\n'), stats }
  } catch {
    throw Error('Record rejected')
  } finally {
    engine.free()
  }
}
export async function saveNew(path, output) {
  let handle
  try {
    handle = await open(path, 'wx', 0o600)
    await handle.writeFile(output + '\n', { encoding: 'utf8' })
    await handle.close()
  } catch {
    if (handle) await handle.close().catch(() => {})
    throw Error('Cannot create file. Choose a new local path.')
  }
}
