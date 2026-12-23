import { createRequire } from 'node:module'

export type Json = null | boolean | number | string | Json[] | { [key: string]: Json }
export type Event = Json[] | { [key: string]: Json }
export type Action =
  | { type: 'redact' | 'remove' | 'email' }
  | { type: 'mask'; keep_start: number; keep_end: number }
  | { type: 'replace'; value: string }

export type Rule = ({ field: string; path?: never } | { path: string; field?: never }) & {
  action: Action
}
export interface Options {
  mode?: 'standard' | 'strict' | 'custom'
  fields?: string[]
  replacement?: string
  rules?: Rule[]
  limits?: { max_depth?: number; max_record_size?: number }
}
export interface Stats {
  records: number
  inputBytes: number
  outputBytes: number
  matched: number
  changed: number
  removed: number
}
export interface Report<T> {
  output: T
  stats: Stats
}
export interface BatchLimits {
  maxRecords?: number
  maxBytes?: number
}
export interface Redactor {
  (input: Event): Event
  json(input: string): string
  report(input: string): Report<string>
  batchJson(input: Iterable<string>, limits?: BatchLimits): Report<string[]>
  batch(input: Iterable<Event>, limits?: BatchLimits): Event[]
  stream(input: Iterable<Event> | AsyncIterable<Event>): AsyncGenerator<Event>
}

interface Native {
  redact(input: string): string
  report(input: string): Report<string>
  batch(input: string[], maxRecords: number, maxBytes: number): Report<string[]>
}
const { NativeRedactor }: { NativeRedactor: new (config: string) => Native } =
  createRequire(__filename)('./logveil.node')

export class LogVeilError extends Error {
  constructor(public readonly code: 'CONFIG' | 'RECORD') {
    super(code === 'CONFIG' ? 'Invalid redaction configuration' : 'Record rejected by LogVeil')
    this.name = 'LogVeilError'
  }
}

// Snapshot data properties only. Skip serializers and reject cycles, sparse arrays,
// non-finite numbers and non-JSON values instead of silently coercing them.
function snapshot(input: unknown, depth: number, budget: { remaining: number }): Json {
  if (--budget.remaining < 0) throw new LogVeilError('RECORD')
  if (input === null || typeof input === 'boolean') return input
  if (typeof input === 'string') {
    if ((budget.remaining -= input.length) < 0) throw new LogVeilError('RECORD')
    return input
  }
  if (typeof input === 'number' && Number.isFinite(input)) return input
  if (typeof input !== 'object' || depth < 1) throw new LogVeilError('RECORD')
  const plain = Object.getPrototypeOf(input)
  const array = Array.isArray(input)
  if (!array && plain !== Object.prototype && plain !== null) throw new LogVeilError('RECORD')
  const output: Record<string, Json> = Object.create(null)
  const list: Json[] = []
  for (const key of Object.keys(input)) {
    const desc = Object.getOwnPropertyDescriptor(input, key)
    if (!desc || !('value' in desc)) throw new LogVeilError('RECORD')
    if (array) {
      if (key !== String(list.length)) throw new LogVeilError('RECORD')
      list.push(snapshot(desc.value, depth - 1, budget))
    } else {
      budget.remaining -= key.length
      output[key] = snapshot(desc.value, depth - 1, budget)
    }
  }
  if (array && list.length !== input.length) throw new LogVeilError('RECORD')
  return array ? list : output
}

// UTF-8 conversion would otherwise silently replace unpaired UTF-16 surrogates.
function validRaw(value: unknown, maxSize: number): value is string {
  return typeof value === 'string' && value.length <= maxSize && !/[\ud800-\udfff]/u.test(value)
}

/** Compile a policy once. Each invocation returns a fresh JSON event or throws. */
export function createRedactor(options: Options = {}): Redactor {
  let engine: Native
  let maxSize: number, depth: number
  try {
    if (!options || typeof options !== 'object' || Array.isArray(options))
      throw new LogVeilError('CONFIG')
    const { limits = {}, ...redaction } = snapshot(options, 12, { remaining: 65536 }) as Options
    engine = new NativeRedactor(JSON.stringify({ redaction, limits }))
    maxSize = limits.max_record_size ?? 1048576
    depth = limits.max_depth ?? 64
  } catch {
    throw new LogVeilError('CONFIG')
  }
  const json = (input: string): string => {
    try {
      if (!validRaw(input, maxSize)) throw new LogVeilError('RECORD')
      return engine.redact(input)
    } catch {
      throw new LogVeilError('RECORD')
    }
  }
  const redact = (input: Event): Event => {
    try {
      return JSON.parse(
        json(JSON.stringify(snapshot(input, depth, { remaining: maxSize }))),
      ) as Event
    } catch {
      throw new LogVeilError('RECORD')
    }
  }
  function report(input: string): Report<string> {
    try {
      if (validRaw(input, maxSize)) return engine.report(input)
    } catch {
      throw new LogVeilError('RECORD')
    }
    throw new LogVeilError('RECORD')
  }
  function batchJson(input: Iterable<string>, limits: BatchLimits = {}): Report<string[]> {
    try {
      const { maxRecords = 4096, maxBytes = 16777216 } = limits
      if (
        !Number.isSafeInteger(maxRecords) ||
        maxRecords < 1 ||
        maxRecords > 65536 ||
        !Number.isSafeInteger(maxBytes) ||
        maxBytes < 1 ||
        maxBytes > 268435456
      )
        throw new LogVeilError('RECORD')
      const records: string[] = []
      let size = 0
      for (const record of input) {
        if (!validRaw(record, maxSize) || records.length >= maxRecords)
          throw new LogVeilError('RECORD')
        const bytes = Buffer.byteLength(record)
        size += bytes
        if (size > maxBytes || bytes > maxSize) throw new LogVeilError('RECORD')
        records.push(record)
      }
      return engine.batch(records, maxRecords, maxBytes)
    } catch {
      throw new LogVeilError('RECORD')
    }
  }
  function batch(input: Iterable<Event>, limits?: BatchLimits): Event[] {
    function* serialized() {
      for (const item of input) yield JSON.stringify(snapshot(item, depth, { remaining: maxSize }))
    }
    return batchJson(serialized(), limits).output.map((text) => JSON.parse(text) as Event)
  }
  async function* stream(input: Iterable<Event> | AsyncIterable<Event>): AsyncGenerator<Event> {
    try {
      for await (const item of input) yield redact(item)
    } catch {
      throw new LogVeilError('RECORD')
    }
  }
  return Object.assign(redact, { json, report, batchJson, batch, stream })
}
