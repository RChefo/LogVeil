import { useState } from 'react'
import { ArrowRight, TerminalWindow } from '@phosphor-icons/react'
import { Copy } from './Controls'
import { Engine } from './engine/logveil'
import { loadEngine } from './redact'
import events from '../../../examples/events.ndjson?raw'
import config from '../../../examples/logveil.json?raw'

const setup = {
  CLI: [
    'cargo install --locked --path crates/logveil-cli',
    'logveil redact examples/events.ndjson --config examples/logveil.json --stats',
    'Build with stable Rust. Use --format json for a single multiline event.',
  ],
  Rust: [
    'cargo build --locked -p logveil-core',
    String.raw`let engine = logveil_core::Redactor::default();
let result = engine.redact_json(br#"{"token":"DEMO"}"#)?;
println!("{}", result.output);`,
    'Add logveil-core as a path dependency. Use the snippet in a function returning Result.',
  ],
  'Node.js': [
    'npm ci\nnpm run build:sdk',
    `import { createRedactor } from '@rchefo/logveil'

const redact = createRedactor({ mode: 'strict' })
console.log(redact({ token: 'DEMO', status: 200 }))`,
    'Use Node 22.13+ with Rust. The local workspace includes TypeScript definitions.',
  ],
  Python: [
    'python -m pip install ./packages/python',
    `from logveil_sdk import Redactor

engine = Redactor(mode="strict")
print(engine.redact({"token": "DEMO", "status": 200}))`,
    'Use Python 3.10+ in a virtual environment with a Rust toolchain.',
  ],
  Go: [
    'cargo build --release -p logveil-cli\ngo -C integrations/go build ./...',
    'go -C integrations/go run ./cmd/example',
    'Set LOGVEIL_BIN to the absolute path of the release CLI. The Go module reuses one local process.',
  ],
  Java: [
    'cargo build --release -p logveil-cli\nmvn -f integrations/java/pom.xml verify',
    'java -cp integrations/java/client/target/logveil-client-0.1.0-rc.4.jar integrations/java/Example.java',
    'Set LOGVEIL_BIN to the absolute path of the release CLI. Use Maven and a JDK with Java 17 or later.',
  ],
  WebAssembly: [
    'rustup target add wasm32-unknown-unknown\nnpm ci\nnpm run build:wasm',
    `import init, { Engine } from './packages/wasm/engine/logveil.js'
await init()
const engine = new Engine('{}')
try {
  console.log(engine.redact('{"token":"DEMO"}'))
} finally {
  engine.free()
}`,
    'The checkout includes a locked bindings generator. Run the example as a browser module from the checkout root over local HTTP.',
  ],
}
export function Snippet({ code, label = 'Copy code' }: { code: string; label?: string }) {
  return (
    <div className="snippet">
      <pre>
        <code>{code}</code>
      </pre>
      <Copy label={label} value={code} />
    </div>
  )
}
function ExampleOutput({ sdk }: { sdk: keyof typeof setup }) {
  const [result, setResult] = useState('')
  const [state, setState] = useState<'idle' | 'loading' | 'failed' | 'shown'>('idle')
  const run = async () => {
    if (state === 'shown') {
      setState('idle')
      return
    }
    setState('loading')
    try {
      await loadEngine()
      const engine = new Engine(
        sdk === 'CLI'
          ? config
          : sdk === 'Rust' || sdk === 'WebAssembly'
            ? '{}'
            : '{"redaction":{"mode":"strict"}}',
      )
      try {
        const sample =
          sdk === 'CLI'
            ? events.trim().split(/\r?\n/)
            : [
                JSON.stringify({
                  token: 'DEMO',
                  ...(sdk === 'Node.js' || sdk === 'Python' ? { status: 200 } : {}),
                  ...(sdk === 'Go' || sdk === 'Java' ? { id: 1 } : {}),
                }),
              ]
        setResult(sample.map((raw) => engine.redact(raw)).join('\n'))
        setState('shown')
      } finally {
        engine.free()
      }
    } catch {
      setState('failed')
    }
  }
  return (
    <>
      <button
        className="btn outline"
        aria-expanded={state === 'shown'}
        disabled={state === 'loading'}
        onClick={run}
      >
        {state === 'shown' ? 'Hide result' : state === 'loading' ? 'Loading…' : 'Preview result'}
      </button>
      {state === 'failed' && <p role="alert">Local sample unavailable.</p>}
      {state === 'shown' && (
        <div className="sdk-result">
          <p>Same sample and policy in local WebAssembly. The preview shows compact JSON.</p>
          <Snippet code={result} label="Copy preview" />
        </div>
      )}
    </>
  )
}
export function SDK() {
  const [sdk, set] = useState<keyof typeof setup>('CLI')
  const [install, example, note] = setup[sdk]
  return (
    <div className="sdk">
      <div role="group" aria-label="Select SDK" className="sdk-tabs">
        {(Object.keys(setup) as (keyof typeof setup)[]).map((name) => (
          <button key={name} aria-pressed={sdk === name} onClick={() => set(name)}>
            {name}
          </button>
        ))}
      </div>
      <div className="sdk-body" key={sdk}>
        <div>
          <div className="eyebrow">
            <TerminalWindow /> Local setup
          </div>
          <Snippet code={install} label="Copy setup" />
          <p>{note}</p>
        </div>
        <div>
          <div className="eyebrow">Example · {sdk}</div>
          <Snippet code={example} label="Copy example" />
          <ExampleOutput sdk={sdk} />
          <a
            className="learn"
            href={
              sdk === 'CLI'
                ? '#/docs/start'
                : sdk === 'Go' || sdk === 'Java'
                  ? '#/docs/clients'
                  : '#/docs/sdk'
            }
          >
            Read the guide <ArrowRight />
          </a>
        </div>
      </div>
    </div>
  )
}
