import { useState } from 'react'
import { Snippet } from './SDK'
import runs from '../../../benchmarks/phase4/repeat/throughput.csv?raw'

const rows = runs
  .trim()
  .split(/\r?\n/)
  .slice(1)
  .map((s) => s.split(','))
  .filter((r) => r[5] === '1')
const number = (v: number) => v.toLocaleString('en-US', { maximumFractionDigits: 1 })
function summarize(version: string, shape: string) {
  const group = rows.filter((r) => r[0] === version && r[1] === shape)
  const values = (column: number) => group.map((r) => Number(r[column])).sort((a, b) => a - b)
  const median = (column: number) => values(column)[Math.floor(group.length / 2)]
  return { rates: values(8), speed: median(8), mb: median(9), latency: [12, 13, 14].map(median) }
}
export function Benchmarks() {
  const [shape, set] = useState('flat')
  const pairs = ['before', 'after'].map((v) => summarize(v, shape))
  const peak = Math.max(...pairs.flatMap((r) => r.rates))
  return (
    <main tabIndex={-1} className="wrap article bench">
      <div className="eyebrow">
        <span className="bar" />
        Measurement notes · Windows x64
      </div>
      <h1>Benchmarks</h1>
      <p>
        Compare parsing, field matching and serialization on the same synthetic record. Each point
        represents a separate process doing one million operations.
      </p>
      <div className="seg" role="group" aria-label="Record shape">
        {['flat', 'nested'].map((s) => (
          <button key={s} aria-pressed={s === shape} onClick={() => set(s)}>
            {s} · {s === 'flat' ? 133 : 291} B
          </button>
        ))}
      </div>
      <div aria-live="polite" className="plots">
        {pairs.map((p, i) => (
          <div key={i}>
            <div className="eyebrow">{i ? 'v0.1.0-rc.3' : 'v0.1.0-rc.2'}</div>
            <strong>{number(p.speed)}</strong> <span>records/s</span>
            <div className="axis" aria-hidden="true">
              {p.rates.map((rate, k) => (
                <i key={k} style={{ left: (100 * rate) / peak + '%' }} />
              ))}
              <b style={{ left: (100 * p.speed) / peak + '%' }} />
            </div>
            <p>
              Range {number(p.rates[0])} – {number(p.rates[p.rates.length - 1])}
            </p>
            <dl>
              {['MB/s', 'P50 ns', 'P95 ns', 'P99 ns'].map((unit, k) => (
                <div key={unit}>
                  <dt>{unit}</dt>
                  <dd>{number([p.mb, ...p.latency][k])}</dd>
                </div>
              ))}
            </dl>
          </div>
        ))}
      </div>
      <h2>How to read these results</h2>
      <p>
        The vertical mark shows median throughput. The points share a scale from zero to the fastest
        run for the selected record. Each latency is the median of nine per-run percentiles, sampled
        separately over 30,000 calls.
      </p>
      <p>
        One pinned thread on a Ryzen 7 5700X with Windows 11 Pro, 50,000 warm-up iterations per
        process, nine alternating pairs. The host was shared. The spread includes scheduling noise,
        so small differences may disappear on another run.
      </p>
      <h2>Reproduce locally</h2>
      <p>
        Run the candidate probe from the checkout root. The command below runs one unpinned process.
        For paired builds, allocation counts and CPU affinity see BENCHMARKS.md.
      </p>
      <Snippet
        code={
          'cargo run --release --locked --manifest-path benchmarks/probe/Cargo.toml -- ' +
          shape +
          ' 1000000 50000 1'
        }
      />
    </main>
  )
}
