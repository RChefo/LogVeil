import {
  appendFileSync,
  closeSync,
  fstatSync,
  openSync,
  readFileSync,
  readSync,
  realpathSync,
  writeSync,
} from 'node:fs'
import { basename, dirname, isAbsolute, join, relative, resolve, sep } from 'node:path'
import { Engine, initSync } from './engine/logveil.js'

function processFile(env) {
  const root = realpathSync(env.GITHUB_WORKSPACE)
  function local(file, create = false) {
    if (!file || isAbsolute(file)) throw Error()
    const path = resolve(root, file)
    const real = create ? join(realpathSync(dirname(path)), basename(path)) : realpathSync(path)
    const rel = relative(root, real)
    if (!rel || isAbsolute(rel) || rel.split(sep)[0] === '..') throw Error()
    return real
  }
  const input = local(env.LOGVEIL_INPUT)
  const output = local(env.LOGVEIL_OUTPUT, true)
  const format = env.LOGVEIL_FORMAT ?? 'ndjson'
  if (!['json', 'ndjson'].includes(format)) throw Error()
  const decoder = new TextDecoder('utf-8', { fatal: true, ignoreBOM: true })
  let settings
  if (env.LOGVEIL_CONFIG) {
    const fd = openSync(local(env.LOGVEIL_CONFIG), 'r')
    try {
      const info = fstatSync(fd)
      if (!info.isFile() || info.size > 65536) throw Error()
      const raw = Buffer.alloc(65537)
      const n = readSync(fd, raw)
      if (n !== info.size) throw Error()
      settings = decoder.decode(raw.subarray(0, n))
    } finally {
      closeSync(fd)
    }
  } else {
    const mode = env.LOGVEIL_PROFILE ?? 'strict'
    if (!['standard', 'strict'].includes(mode)) throw Error()
    settings = JSON.stringify({ redaction: { mode } })
  }
  initSync({ module: readFileSync(new URL('./engine/logveil_bg.wasm', import.meta.url)) })
  const engine = new Engine(settings)
  let records = 0,
    changed = 0,
    read,
    write
  try {
    read = openSync(input, 'r')
    if (!fstatSync(read).isFile()) throw Error()
    write = openSync(output, 'wx', 0o600)
    const limit = JSON.parse(settings).limits?.max_record_size ?? 1048576
    const line = Buffer.alloc(limit + 1)
    let size = 0
    function flush(newline = false) {
      if (newline && line[size - 1] === 13) size--
      if (size > limit) throw Error()
      const text = decoder.decode(line.subarray(0, size))
      size = 0
      if (format === 'ndjson' && /^[\t\r ]*$/.test(text)) return
      const result = Buffer.from(engine.redact(text) + '\n')
      for (let pos = 0; pos < result.length;) {
        const n = writeSync(write, result, pos, result.length - pos)
        if (!n) throw Error()
        pos += n
      }
      records++
      changed += engine.changed
    }
    const buffer = Buffer.alloc(65536)
    for (let n; (n = readSync(read, buffer)) > 0;) {
      let start = 0
      while (start < n) {
        const next = format === 'ndjson' ? buffer.subarray(0, n).indexOf(10, start) : -1
        const end = next < 0 ? n : next
        if (size + end - start > line.length) throw Error()
        size += buffer.copy(line, size, start, end)
        if (next >= 0) flush(true)
        start = end + 1
      }
    }
    if (size || format === 'json') flush()
  } finally {
    engine.free()
    if (read !== undefined) closeSync(read)
    if (write !== undefined) closeSync(write)
  }
  appendFileSync(env.GITHUB_OUTPUT, 'records=' + records + '\nchanged=' + changed + '\n')
}
try {
  processFile(process.env)
} catch {
  process.stderr.write('::error::LogVeil processing failed. Discard the output file.\n')
  process.exitCode = 1
}
