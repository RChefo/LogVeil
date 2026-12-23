import init, { Engine } from './engine/logveil'
import { applyEdits, format, visit } from 'jsonc-parser'
import type { Rule, Options } from '@rchefo/logveil'

export type Profile = NonNullable<Options['mode']>
export type { Rule }
export const samples = {
  'API request': {
    event: 'user.login',
    status: 200,
    user: { name: 'RChefo', email: 'demo@example.invalid', password: 'DEMO_PASSWORD' },
    headers: { authorization: 'Bearer DEMO_TOKEN' },
    duration_ms: 24,
  },
  Checkout: {
    event: 'order.created',
    amount: 42,
    items: [{ sku: 'LV-07', quantity: 2 }],
    payment: { cardNumber: 'DEMO_CARD', cvv: 'DEMO' },
    customer: { phone: 'DEMO_PHONE' },
  },
  Infrastructure: {
    service: 'worker',
    env: { DATABASE_URL: 'DEMO_DATABASE', REGION: 'test', DEMO_CUSTOM: 'sample' },
    client_ip: '192.0.2.1',
    attempt: 3,
  },
  'Arabic text': {
    event: 'profile.update',
    name: 'مستخدم تجريبي',
    email: 'تجربة@example.invalid',
    country: 'مصر',
    password: 'بيانات تجريبية',
  },
}
const presetFiles = import.meta.glob<{ redaction: { fields: string[] } }>(
  '../../../presets/*.json',
  { eager: true, import: 'default' },
)
export const presets = Object.fromEntries(
  Object.entries(presetFiles).map(([name, config]) => [
    name.split('/').pop()!.slice(0, -5),
    config.redaction.fields,
  ]),
)
export type Sample = keyof typeof samples
export const sampleText = (name: Sample) => JSON.stringify(samples[name], null, 2)
let loading: ReturnType<typeof init> | undefined
export const loadEngine = () => (loading ??= init())

export function pretty(raw: string) {
  return applyEdits(raw, format(raw, undefined, { insertSpaces: true, tabSize: 2, eol: '\n' }))
}

export interface Preview {
  error?: string
  output: string
  matched: number
  changed: number
  removed: number
  ms: number
  marks: [number, number][]
}

const empty: Preview = { output: '', matched: 0, changed: 0, removed: 0, ms: 0, marks: [] }
const max = 65536
export function preview(
  ready: boolean,
  raw: string,
  mode: Profile,
  rules: Rule[],
  fields: string[] = [],
): Preview {
  if (!ready || !raw.trim()) return empty
  if (raw.length > max || new TextEncoder().encode(raw).length > max)
    return { ...empty, error: 'Preview limit is 64 KiB. Use the CLI for larger records.' }
  if (mode === 'custom' && !rules.length)
    return { ...empty, error: 'Custom mode needs a rule. Built-in fields are off.' }
  let engine: Engine
  try {
    engine = new Engine(
      JSON.stringify({ redaction: { mode, rules, fields }, limits: { max_record_size: max } }),
    )
  } catch {
    return { ...empty, error: 'Invalid rules. Check selectors, duplicates and masking limits.' }
  }
  try {
    const start = performance.now()
    const compact = engine.redact(raw)
    const ms = performance.now() - start
    const output = pretty(compact)
    // The Rust engine decides every change. These ranges only decorate the result.
    const marks: [number, number][] = []
    const input = JSON.parse(raw)
    visit(output, {
      onLiteralValue(value, offset, length, _line, _column, path) {
        const old = path().reduce((existing, key) => existing[key], input)
        if (value !== old) marks.push([offset, offset + length])
      },
    })
    return {
      output,
      ms,
      matched: engine.matched,
      changed: engine.changed,
      removed: engine.removed,
      marks,
    }
  } catch {
    return { ...empty, error: 'Record rejected. Check JSON syntax, duplicate keys and nesting.' }
  } finally {
    engine.free()
  }
}
