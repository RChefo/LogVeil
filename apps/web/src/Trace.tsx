// Parallel cubic splines form two folds of the same continuous ribbon.
const strands = Array.from({ length: 49 }, (_, n) => n / 48)
function line(t: number) {
  return [
    'M',
    26 + 58 * t,
    108 + 130 * t,
    'C',
    155 + 116 * t,
    -30 + 290 * t,
    184 + 87 * t,
    356 + 106 * t,
    316 + 9 * t,
    339 - 78 * t,
    'S',
    426 + 104 * t,
    71 - 101 * t,
    565 + 24 * t,
    48 + 124 * t,
  ].join(' ')
}
export function Trace() {
  return (
    <svg className="trace" viewBox="0 0 620 424" aria-hidden="true" fill="none">
      <defs>
        <pattern id="dots" width="15" height="15" patternUnits="userSpaceOnUse">
          <circle cx="1" cy="1" r="0.85" fill="currentColor" />
        </pattern>
        <linearGradient id="ink" x1="0" x2="1" y1=".5" y2=".5">
          <stop stopColor="var(--trace-mid)" />
          <stop offset=".26" stopColor="var(--trace-deep)" />
          <stop offset=".56" stopColor="var(--trace-mid)" />
          <stop offset=".82" stopColor="var(--trace-deep)" />
          <stop offset="1" stopColor="var(--trace-mid)" />
        </linearGradient>
      </defs>
      <path d="M0 0H620V424H0Z" fill="url(#dots)" opacity=".23" />
      {[
        [16, 16],
        [601, 16],
        [16, 406],
        [601, 406],
      ].map(([x, y]) => (
        <path
          key={x + '-' + y}
          d={`M${x - 6} ${y}h12m-6 -6v12`}
          stroke="currentColor"
          opacity=".65"
        />
      ))}
      <g stroke="url(#ink)" strokeWidth="1.34">
        {strands.map((t) => (
          <path key={t} d={line(t)} />
        ))}
      </g>
      <g stroke="var(--trace-light)" strokeWidth="3.35">
        {strands.slice(31, 36).map((t) => (
          <path key={t} d={line(t)} />
        ))}
      </g>
      <text x="42" y="409" fill="currentColor" fontSize="11" letterSpacing="1.1">
        FIG. 01
      </text>
      <text x="580" y="409" fill="currentColor" fontSize="11" letterSpacing="1.1" textAnchor="end">
        LOGVEIL / FIELD MASKING
      </text>
    </svg>
  )
}
