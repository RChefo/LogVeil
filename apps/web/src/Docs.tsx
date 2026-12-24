import { useState } from 'react'
import { ArrowUpRight, MagnifyingGlass } from '@phosphor-icons/react'
import { SDK, Snippet } from './SDK'
import { presets } from './redact'
export { Benchmarks } from './Benchmarks'

type Topic = {
  title: string
  intro: string
  sections: [heading: string, body: string, example?: string][]
}

const topics: Record<string, Topic> = {
  start: {
    title: 'Quick start',
    intro:
      'Redact a structured event before it reaches a log sink. Use the RC4 source or verified preview files. Start in the root of a local checkout with stable Rust installed.',
    sections: [
      [
        'Install the CLI',
        'Run from the root of the verified RC4 source. To skip the build, extract the CLI for your operating system and CPU. The Docker guide also covers the public Linux image.',
        'cargo install --locked --path crates/logveil-cli',
      ],
      [
        'Process an example',
        'NDJSON uses one JSON object or array per line. The output goes to stdout. Statistics and fixed errors go to stderr. Omit the file to use stdin.',
        'logveil redact examples/events.ndjson --config examples/logveil.json --stats',
      ],
      [
        'Save a policy',
        'Initialize a strict configuration in a fresh directory. Validate it before use and pass the file explicitly.',
        'logveil init\nlogveil validate-config',
      ],
      [
        'Write a new file',
        'Choose an unused path. For a single multiline document, pass --format json or supply a .json file.',
        'logveil redact examples/events.ndjson --config examples/logveil.toml --output clean.ndjson',
      ],
    ],
  },
  rules: {
    title: 'Fields and paths',
    intro:
      'Use a field to match a key anywhere, or a path to limit the change to part of an event. Match the actual schema of your logs.',
    sections: [
      [
        'Choose a profile',
        'Standard masks email addresses and replaces other known fields. Strict replaces email too. Custom disables all defaults and requires at least one field or rule. Explicit rules override defaults, including strict.',
      ],
      [
        'Target nested data',
        'A star consumes one array index or object key. Use a zero-based index for a single element. End paths on an object key. The first matching path wins over a field rule. Matched parents cover their entire contents.',
        '[[redaction.rules]]\npath = "users.*.phone"\naction = { type = "mask", keep_start = 0, keep_end = 2 }',
      ],
      [
        'Match a field',
        'Key matching lowercases Unicode and ignores ASCII spaces, underscores and hyphens. A key containing a literal dot requires a field selector.',
        '[[redaction.rules]]\nfield = "x.private"\naction = { type = "remove" }',
      ],
      [
        'Select an action',
        'Redact applies the policy replacement. Remove deletes a member. Replace uses a literal value. Mask counts Unicode scalar values and inserts three stars, with up to 128 visible characters combined. Email can retain the domain. Use strict replacement for full concealment.',
      ],
    ],
  },
  config: {
    title: 'Configuration',
    intro:
      'Supply TOML or JSON with the same keys. Configuration files are limited to 65,536 bytes. Keep policy files, filenames and replacement strings free of sensitive data.',
    sections: [
      [
        'Redaction',
        'Set mode to strict, standard or custom. Add up to 256 fields and rules combined. A replacement must be 1 to 256 bytes of printable text. Disabling redaction and enabling telemetry are rejected.',
        '[redaction]\nenabled = true\nmode = "strict"\nfields = ["internal_id"]\nreplacement = "[REDACTED]"\n\n[[redaction.rules]]\npath = "env.DEMO_SECRET"\naction = { type = "remove" }',
      ],
      [
        'Resource limits',
        'Set max_depth from 1 to 96 and max_record_size from 1 to 16,777,216 UTF-8 bytes, including whitespace. The limits below are defaults. Each integration can apply a smaller bound.',
        '[limits]\nmax_depth = 64\nmax_record_size = 1048576\n\n[privacy]\ntelemetry = false',
      ],
      [
        'Validate before use',
        'Unknown options and unsupported values reject the configuration. Check a local preset with the CLI.',
        'logveil validate-config --config presets/rest-api.json',
      ],
    ],
  },
  presets: {
    title: 'Policy presets',
    intro:
      'Each preset extends strict mode. Copy the JSON file and edit redaction.fields or append path rules for your schema. The playground includes all ten. These examples provide no compliance assurance.',
    sections: Object.entries(presets).map(([name, fields]) => [
      name.replaceAll('-', ' '),
      'Adds ' +
        fields.join(', ') +
        '. Other aliases and values embedded in strings may pass through.',
      'logveil redact examples/events.ndjson --config presets/' + name + '.json',
    ]),
  },
  sdk: {
    title: 'SDK reference',
    intro:
      'Compile a policy once and reuse it. Choose a runtime for a source build or use the matching signed RC4 files. Use the raw JSON interfaces to check for duplicate keys before an object parser discards them.',
    sections: [
      [
        'Rust',
        'Redactor::new accepts a Policy and Limits. redact_json takes bytes and returns a Report. redact_into reuses an output buffer. redact_batch is all-or-error. redact_ndjson can emit valid lines before a failure.',
      ],
      [
        'Node.js and TypeScript',
        'For the signed npm archive, install ./rchefo-logveil-0.1.0-rc.4.tgz with npm. createRedactor returns a callable function with json, report, batchJson, batch and stream methods. Use for await to consume events with backpressure. Numbers in JS objects have JavaScript precision.',
        'import { createRedactor } from "@rchefo/logveil"\nconst redact = createRedactor({ mode: "strict" })\nconst { output, stats } = redact.report(\'{"token":"DEMO"}\')',
      ],
      [
        'Python',
        'Install the matching logveil-sdk 0.1.0rc4 wheel in a virtual environment. Redactor defaults to strict. Use redact, redact_json, batch, batch_json, report, stream or ndjson. The logging helper accepts a structured event. A failed sink must drop it.',
        'from logveil_sdk import Redactor\n\nengine = Redactor(mode="strict")\nclean, counts = engine.report(\'{"token":"DEMO"}\')',
      ],
      [
        'WebAssembly',
        'For the signed npm archive, install ./rchefo-logveil-wasm-0.1.0-rc.4.tgz with npm. Initialize the module once. Construct Engine with a JSON configuration string. Read matched, changed and removed immediately after redact. Call free when done.',
      ],
    ],
  },
  runtime: {
    title: 'Async processing',
    intro:
      'The optional logveil-runtime crate uses Tokio. Processor clones share a compiled policy and a semaphore. Keep input queues bounded at the caller too.',
    sections: [
      [
        'Ordered batches',
        'Processor::batch captures one revision and preserves source order. Defaults are four workers, 4,096 records and 16 MiB per batch. The maximum record must fit within max_bytes divided by workers.',
      ],
      [
        'Hot reload',
        'Run this example with a trusted TOML file. Replace the file atomically. watch_file polls for edits and rejects malformed updates. update requires the current revision from snapshot. Stale writers cannot overwrite newer policies.',
        'cargo run -p logveil-runtime --example live -- examples/logveil.toml',
      ],
      [
        'Backpressure and stop',
        'stream reads complete NDJSON records into a window capped at the worker count. Each accepted record keeps its own revision. A blocked sink pauses intake. Signal true or close the watch channel to drain, flush and discard an unfinished line. EOF accepts a final line without a newline.',
      ],
    ],
  },
  clients: {
    title: 'Go, Java and Spring',
    intro:
      'These clients share a long-running CLI process per instance. Build the local release binary and set LOGVEIL_BIN to its absolute path. Send one compact JSON event per call.',
    sections: [
      [
        'Go client',
        'Use New with Options and call Redact with a context. Use an absolute Config path or a Profile. Close the client when done. Recreate the client after pipe errors.',
        'go -C integrations/go test ./...\ngo -C integrations/go run ./cmd/example',
      ],
      [
        'Java client',
        'Use a JDK 17 or later with Maven. LogVeil is AutoCloseable. Use try-with-resources and a finite timeout. The example takes its binary path from the environment.',
        'mvn -f integrations/java/pom.xml verify\njava -cp integrations/java/client/target/logveil-client-0.1.0-rc.4.jar integrations/java/Example.java',
      ],
      [
        'Spring Boot',
        'Install the local reactor with Maven install. Include the Spring module and set logveil.binary in application.properties. The auto-configuration supplies a single managed client unless the application defines one.',
        'logveil.binary=/opt/logveil/logveil\nlogveil.config=/opt/logveil/presets/web.json\nlogveil.timeout=5s\nlogveil.max-bytes=1048576',
      ],
    ],
  },
  integrations: {
    title: 'Integrations',
    intro:
      'All examples use local components. Keep the original source and rejected inputs out of log exporters, build artifacts and diagnostic messages.',
    sections: [
      [
        'OpenTelemetry',
        'Install the Python extra. Wrap a trusted exporter with RedactingExporter before handing it to a log processor. The example uses an in-memory sink. Only structured body and attributes are selected. Review every downstream processor.',
        'python -m pip install "./packages/python[otel]"\npython integrations/opentelemetry/example.py',
      ],
      [
        'Docker',
        'Pull the public GHCR preview for Linux x64 or ARM64. Pass NDJSON on stdin. The container runs as a non-root user with a read-only filesystem and no network in this example.',
        'docker pull ghcr.io/rchefo/logveil:0.1.0-rc.4\ndocker run --rm -i --network none --read-only --cap-drop ALL ghcr.io/rchefo/logveil:0.1.0-rc.4 redact --profile strict',
      ],
      [
        'Offline image',
        'Verify the Linux amd64 release archive before loading it. On ARM64 use logveil-arm64.tar. Supply NDJSON on stdin. Use --config /presets/rest-api.json to apply a bundled preset.',
        'docker load -i logveil-amd64.tar\ndocker run --rm -i --network none --read-only --cap-drop ALL logveil:local redact --profile strict',
      ],
      [
        'GitHub Actions',
        'Build with npm run build:wasm first or extract the bundled action into integrations/action. Use Node 22.13+ and Bash. Use workspace-relative paths and a fresh output. Consume output only on success.',
        '- uses: ./integrations/action\n  with:\n    input: examples/events.ndjson\n    output: clean.ndjson\n    config: examples/logveil.json',
      ],
      [
        'VS Code',
        'Verify the RC4 release VSIX before installation. Select JSON or NDJSON and choose LogVeil in the Command Palette. Review the redacted preview before copying. Compare intentionally displays the original. Export requires a new local file.',
        'code --install-extension ./logveil-0.1.0-rc.4.vsix',
      ],
    ],
  },
  errors: {
    title: 'Failure handling',
    intro:
      'Drop the failed event. Record a fixed message or aggregate counter. Never retry by logging the original value, request or exception.',
    sections: [
      [
        'Exit status',
        '0 means success. 2 indicates arguments or configuration, 3 a rejected record and 4 a file or stream error. Processing stops on failure. Earlier redacted lines may already have been written.',
      ],
      [
        'SDK errors',
        'Node throws LogVeilError with code CONFIG or RECORD. Rust returns a Result. Python raises RedactionError or ConfigurationError. Protect your own exception handlers and disable local-variable capture.',
      ],
      [
        'Streaming failures',
        'Discard incomplete files and check process status before passing output to another system. Never redirect output onto the input file.',
      ],
    ],
  },
  privacy: {
    title: 'Privacy limits',
    intro:
      'LogVeil matches structured field names. Sensitive data in keys, unknown fields, arbitrary messages, URLs and embedded JSON strings can pass through.',
    sections: [
      [
        'Before logging',
        'Select the minimum necessary fields, then apply strict mode. Review overrides, email domains, partial masks and replacement literals. No preset guarantees anonymity.',
      ],
      [
        'In the browser',
        'WebAssembly processes synthetic examples locally. The playground does not save input automatically. Clipboard managers, browser extensions and downloads remain outside its control.',
      ],
      [
        'Outside the engine',
        'Keep raw data away from debugger snapshots, crash dumps and parallel sinks. The engine does not guarantee erasure of process memory. No telemetry is emitted by LogVeil.',
      ],
    ],
  },
}

export function Docs({ page }: { page: string }) {
  const id = Object.hasOwn(topics, page) ? page : 'start'
  const topic = topics[id]
  const [search, setSearch] = useState('')
  const found = Object.entries(topics).filter(([, v]) =>
    [v.title, v.intro, ...v.sections.flat()]
      .join(' ')
      .toLowerCase()
      .includes(search.toLowerCase().trim()),
  )
  const jump = (i: number) => {
    const section = document.getElementById('part-' + i)
    section?.focus()
    section?.scrollIntoView({ block: 'start' })
  }
  return (
    <main className="wrap docs" tabIndex={-1}>
      <nav aria-label="Documentation">
        <label className="search">
          <MagnifyingGlass />
          <input
            type="search"
            aria-label="Search documentation"
            placeholder="Search docs"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === 'Escape') setSearch('')
            }}
          />
        </label>
        <div className="topics">
          {found.map(([key, value]) => (
            <a
              key={key}
              href={'#/docs/' + key}
              aria-current={key === id ? 'page' : undefined}
              onClick={() => setSearch('')}
            >
              {value.title}
            </a>
          ))}
          {!found.length && <p role="status">No matching topics</p>}
        </div>
      </nav>
      <article className="article" key={id}>
        <div className="eyebrow">Documentation · v0.1.0-rc.4</div>
        <h1>{topic.title}</h1>
        <select
          className="section-select"
          aria-label="On this page"
          value=""
          onChange={(e) => jump(Number(e.target.value))}
        >
          <option value="" disabled>
            On this page
          </option>
          {topic.sections.map(([title], i) => (
            <option key={title} value={i}>
              {title}
            </option>
          ))}
        </select>
        <p>{topic.intro}</p>
        {['start', 'sdk', 'integrations'].includes(id) && (
          <p>
            <a href="https://github.com/RChefo/LogVeil/releases/tag/v0.1.0-rc.4" rel="noreferrer">
              RC4 downloads
            </a>
            {' · '}
            <a href="https://github.com/RChefo/LogVeil/blob/main/INSTALL.md" rel="noreferrer">
              Installation and signature checks
            </a>
          </p>
        )}
        {id === 'sdk' && <SDK />}
        {topic.sections.map(([title, body, example], i) => (
          <section key={title}>
            <h2 tabIndex={-1} id={'part-' + i}>
              {title}
            </h2>
            <p>{body}</p>
            {example && <Snippet code={example} />}
          </section>
        ))}
        <a className="learn" href="#/playground">
          Try in playground <ArrowUpRight />
        </a>
      </article>
      <aside>
        <div className="eyebrow">On this page</div>
        {topic.sections.map(([title], i) => (
          <button key={title} onClick={() => jump(i)}>
            {title}
          </button>
        ))}
      </aside>
    </main>
  )
}
