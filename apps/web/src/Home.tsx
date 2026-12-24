import { useState } from 'react'
import {
  ArrowRight,
  ArrowUpRight,
  TerminalWindow,
  CaretDown,
  BookOpen,
  Check,
} from '@phosphor-icons/react'
import { preview, samples, sampleText, type Sample } from './redact'
import { Copy } from './Controls'
import { Trace } from './Trace'
import { SDK } from './SDK'

function Code({ text }: { text: string }) {
  return (
    <pre>
      <code>
        {text.split('\n').map((line, i) => (
          <span className="row" key={i}>
            <span className="num" aria-hidden="true">
              {i + 1}
            </span>
            {line.split(/("[^"]*"|\b\d+\b)/).map((token, index) => {
              const style = token.startsWith('"')
                ? line.includes(token + ':')
                  ? 'key'
                  : token.includes('[REDACTED]') || token.includes('***')
                    ? 'changed'
                    : 'string'
                : /^\d/.test(token)
                  ? 'literal'
                  : ''
              return (
                <span className={style} key={index}>
                  {token}
                </span>
              )
            })}
          </span>
        ))}
      </code>
    </pre>
  )
}

export function Home({ ready }: { ready: boolean }) {
  const [name, setName] = useState<Sample>('API request')
  const [strict, setStrict] = useState(false)
  const [before, setBefore] = useState(false)
  const raw = sampleText(name)
  const result = preview(ready, raw, strict ? 'strict' : 'standard', [])
  return (
    <main tabIndex={-1}>
      <div className="front">
        <Trace />
        <section className="wrap hero">
          <div className="hero-text">
            <div className="eyebrow">
              <span className="bar" />
              Local log redaction
            </div>
            <h1>
              Keep the logs.
              <br />
              <em>Veil the secrets.</em>
            </h1>
            <p>
              Redact sensitive fields in JSON and NDJSON before they reach your logs. One Rust
              engine, from your terminal to the browser.
            </p>
            <div className="ctas">
              <a className="btn solid" href="#/playground">
                Open playground <ArrowUpRight weight="bold" />
              </a>
              <a className="btn outline" href="#/docs">
                <BookOpen />
                Read docs
              </a>
            </div>
          </div>
          <section className="demo" aria-label="Interactive example">
            <div className="demo-controls">
              <label>
                <TerminalWindow weight="bold" />{' '}
                <select
                  value={name}
                  aria-label="Demo dataset"
                  onChange={(e) => setName(e.target.value as Sample)}
                >
                  {Object.keys(samples).map((s) => (
                    <option key={s}>{s}</option>
                  ))}
                </select>
                <CaretDown />
              </label>
              <div className="demo-tools">
                <button role="switch" aria-checked={strict} onClick={() => setStrict(!strict)}>
                  <span className="switch" />
                  Strict mode
                </button>
              </div>
            </div>
            <div className="demo-body">
              <div className="caption">
                <div role="group" aria-label="Preview">
                  <button aria-pressed={before} onClick={() => setBefore(true)}>
                    Input
                  </button>
                  <ArrowRight />
                  <button aria-pressed={!before} onClick={() => setBefore(false)}>
                    Output
                  </button>
                </div>
                <span className="tag" role="status">
                  {ready ? (result.error ? 'Rejected' : result.changed + ' changed') : 'Loading…'}
                </span>
                <Copy value={result.output} />
              </div>
              <div className={before ? 'original' : 'output'} key={String(before) + name + strict}>
                <Code text={before ? raw : result.output} />
              </div>
              {result.error && <p role="alert">{result.error}</p>}
            </div>
            <div className="demo-foot">
              <span className="engine">
                <i />
                {ready ? 'Local WASM' : 'Loading…'}
              </span>
              <a
                href={
                  '#/playground/' +
                  encodeURIComponent(name) +
                  '/' +
                  (strict ? 'strict' : 'standard')
                }
              >
                Edit example <ArrowUpRight />
              </a>
            </div>
          </section>
        </section>
      </div>
      <section className="wrap quick">
        <div className="eyebrow">
          <span className="bar" />
          Quick start
        </div>
        <h2>Choose your runtime.</h2>
        <p>
          Run these commands in the RC4 source tree, or{' '}
          <a href="https://github.com/RChefo/LogVeil/blob/main/INSTALL.md" rel="noreferrer">
            verify a prebuilt download
          </a>
          .
        </p>
        <SDK />
      </section>
      <section className="wrap about">
        <div>
          <div className="eyebrow">
            <span className="bar" />
            How it works
          </div>
          <h2>
            Decide what
            <br /> stays visible.
          </h2>
          <a className="learn" href="#/docs/rules">
            Explore rules <ArrowRight />
          </a>
        </div>
        <div>
          {[
            [
              'Choose fields and paths',
              'Match password at any depth or remove a single field like users.*.phone. Unknown fields and free text remain visible.',
            ],
            [
              'Keep processing local',
              'Run the same rules in a Rust application, a Node process or a browser tab. The engine has no network client or telemetry.',
            ],
            [
              'Handle errors explicitly',
              'Invalid JSON and oversized records produce safe errors. A failed record never falls back to unprocessed input.',
            ],
          ].map(([title, copy]) => (
            <div className="feature" key={title}>
              <Check weight="bold" />
              <div>
                <h3>{title}</h3>
                <p>{copy}</p>
              </div>
            </div>
          ))}
        </div>
      </section>
    </main>
  )
}
