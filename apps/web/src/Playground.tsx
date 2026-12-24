import { useMemo, useState } from 'react'
import {
  ArrowCounterClockwise,
  ArrowRight,
  BracketsCurly,
  Browser,
  Code,
  SlidersHorizontal,
  Trash,
  X,
} from '@phosphor-icons/react'
import { Editor } from './Editor'
import { Copy, Download } from './Controls'
import {
  pretty,
  presets,
  preview,
  samples,
  sampleText,
  type Profile,
  type Rule,
  type Sample,
} from './redact'

function Rules({ rules, setRules }: { rules: Rule[]; setRules: (rules: Rule[]) => void }) {
  const [kind, setKind] = useState('field')
  const [name, setName] = useState('')
  const [action, setAction] = useState<Rule['action']['type']>('redact')
  const [replacement, setReplacement] = useState('')
  const [start, setStart] = useState(1)
  const [end, setEnd] = useState(2)
  return (
    <div className="rules" id="rule-list">
      <p>
        Rules override profile defaults. Paths start at the root. Use <code>*</code> for one array
        index or object key.
      </p>
      <form
        onSubmit={(e) => {
          e.preventDefault()
          const selector = kind === 'field' ? { field: name.trim() } : { path: name.trim() }
          const op =
            action === 'mask'
              ? { type: action, keep_start: start, keep_end: end }
              : action === 'replace'
                ? { type: action, value: replacement }
                : { type: action }
          setRules([...rules, { ...selector, action: op }])
          setName('')
        }}
      >
        <label>
          Match
          <select value={kind} onChange={(e) => setKind(e.target.value)}>
            <option value="field">Field</option>
            <option value="path">Path</option>
          </select>
        </label>
        <label className="grow">
          Selector
          <input
            value={name}
            onChange={(e) => setName(e.target.value)}
            required
            maxLength={256}
            placeholder={kind === 'path' ? 'users.*.id' : 'customer_id'}
          />
        </label>
        <label>
          Action
          <select value={action} onChange={(e) => setAction(e.target.value as typeof action)}>
            <option value="redact">Redact</option>
            <option value="mask">Mask</option>
            <option value="remove">Remove</option>
            <option value="replace">Replace</option>
            <option value="email">Mask email</option>
          </select>
        </label>
        {action === 'replace' && (
          <label>
            Replacement
            <input
              required
              maxLength={256}
              value={replacement}
              onChange={(e) => setReplacement(e.target.value)}
            />
          </label>
        )}
        {action === 'mask' && (
          <>
            <label>
              Keep first
              <input
                required
                type="number"
                min="0"
                max="128"
                value={start}
                onChange={(e) => setStart(Number(e.target.value))}
              />
            </label>
            <label>
              Keep last
              <input
                required
                type="number"
                min="0"
                max="128"
                value={end}
                onChange={(e) => setEnd(Number(e.target.value))}
              />
            </label>
          </>
        )}
        <button className="btn solid" disabled={!name.trim() || rules.length >= 256}>
          Add rule
        </button>
      </form>
      <div className="chips">
        {rules.map((rule, i) => (
          <button
            key={i}
            onClick={() => setRules(rules.filter((_, index) => i !== index))}
            aria-label={'Remove rule ' + (i + 1)}
          >
            {rule.field ?? rule.path} <ArrowRight />
            {rule.action.type}
            <X />
          </button>
        ))}
      </div>
    </div>
  )
}

export function Playground({
  ready,
  example,
  strict,
}: {
  ready: boolean
  example: string
  strict: boolean
}) {
  const [sample, setSample] = useState<Sample>(
    () =>
      (Object.keys(samples) as Sample[]).find((key) => encodeURIComponent(key) === example) ??
      'API request',
  )
  const [preset, apply] = useState('')
  const [view, selectView] = useState<'input' | 'output'>('input')
  const [raw, setRaw] = useState(sampleText(sample))
  const [revision, setRevision] = useState(0)
  const [mode, setMode] = useState<Profile>(strict ? 'strict' : 'standard')
  const [open, setOpen] = useState(false)
  const [rules, setRules] = useState<Rule[]>([])
  const result = useMemo(
    () => preview(ready, raw, mode, rules, presets[preset]),
    [ready, raw, mode, rules, preset],
  )
  const load = (name: Sample) => {
    setSample(name)
    setRaw(sampleText(name))
    setRevision((v) => v + 1)
  }
  return (
    <main tabIndex={-1} className="wrap lab">
      <div className="lab-heading">
        <div>
          <h1>Playground</h1>
          <p>Test your rules on a JSON event. Use synthetic data.</p>
        </div>
        <span className="local">
          <Browser /> Runs locally in your browser
        </span>
      </div>
      <div className="toolbar">
        <label className="select">
          Example
          <select value={sample} onChange={(e) => load(e.target.value as Sample)}>
            {Object.keys(samples).map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </label>
        <div className="seg" role="group" aria-label="Profile">
          {(['standard', 'strict', 'custom'] as const).map((m) => (
            <button
              key={m}
              aria-pressed={mode === m}
              onClick={() => {
                apply('')
                setMode(m)
                if (m === 'custom') setOpen(true)
              }}
            >
              {m}
            </button>
          ))}
        </div>
        <label className="select">
          Preset
          <select
            value={preset}
            onChange={(e) => {
              apply(e.target.value)
              setMode('strict')
            }}
          >
            <option value="">None</option>
            {Object.keys(presets).map((name) => (
              <option key={name} value={name}>
                {name.replaceAll('-', ' ')}
              </option>
            ))}
          </select>
        </label>
        <button className="btn outline" aria-expanded={open} onClick={() => setOpen(!open)}>
          <SlidersHorizontal /> Rules ({rules.length})
        </button>
        <button
          className="btn reset"
          onClick={() => {
            load('API request')
            setMode('standard')
            selectView('input')
            apply('')
            setRules([])
            setOpen(false)
          }}
        >
          <ArrowCounterClockwise /> Reset
        </button>
      </div>
      {preset && (
        <p className="policy">
          Strict profile plus {presets[preset].join(', ')}. Selecting another profile clears this
          preset.
        </p>
      )}
      {open && <Rules rules={rules} setRules={setRules} />}
      {mode === 'custom' && (
        <p className="warning">Custom mode only applies your rules. Built-in fields are off.</p>
      )}
      <div className="seg mobile-views" role="group" aria-label="Editor view">
        {(['input', 'output'] as const).map((p) => (
          <button key={p} onClick={() => selectView(p)} aria-pressed={view === p}>
            {p}
          </button>
        ))}
      </div>
      <section data-view={view} className="studio" aria-label="Redaction preview">
        <div className="panes">
          <div className="pane">
            <div className="pane-bar">
              <BracketsCurly weight="bold" />
              Input <span className="spacer" />
              <button
                className="minor"
                disabled={!result.output}
                onClick={() => setRaw(pretty(raw))}
              >
                <Code />
                Format
              </button>
              <button
                className="icon"
                title="Clear input"
                aria-label="Clear input"
                onClick={() => {
                  setRaw('')
                  setRevision((v) => v + 1)
                }}
              >
                <Trash />
              </button>
            </div>
            <Editor key={revision} value={raw} onInput={setRaw} />
          </div>
          <div className="pane output">
            <div className="pane-bar">
              <ArrowRight weight="bold" />
              Output <span className="spacer" />
              <Copy value={result.output} />
              <Download value={result.output} />
            </div>
            <Editor value={result.output} marks={result.marks} />
          </div>
        </div>
        <div className="status" role="status">
          {result.error ? (
            <span className="error">{result.error}</span>
          ) : result.output ? (
            <>
              <span className="good">
                <i />
                {result.changed} changed
              </span>
              <span>{result.matched} matched</span>
              <span>{result.removed} removed</span>
              <span className="spacer" />
              <span>WASM · {result.ms < 0.01 ? '<0.01' : result.ms.toFixed(2)} ms</span>
            </>
          ) : ready ? (
            'Waiting for JSON'
          ) : (
            'Loading WebAssembly…'
          )}
        </div>
      </section>
      <p className="hint">
        64 KiB preview limit. Unknown fields and free text can contain sensitive data.{' '}
        <a href="#/docs/rules">Read the matching rules</a> or{' '}
        <a href="#/docs/sdk">use the RC4 SDKs</a>.
      </p>
    </main>
  )
}
