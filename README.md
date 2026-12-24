<p align="center"><img src="docs/brand/header.png" alt="LogVeil. Keep the logs. Veil the secrets." width="100%"></p>

# LogVeil

**Redact sensitive fields before JSON reaches your logs.** Keep useful context like status codes, timings and event IDs. One Rust policy runs in native applications, command-line pipelines, the browser and VS Code.

[Try LogVeil](https://rchefo.github.io/LogVeil/) · [Playground](https://rchefo.github.io/LogVeil/#/playground) · [Install and verify](INSTALL.md) · [API](docs/api.md) · [Integration guides](docs/integrations.md) · [Performance](BENCHMARKS.md) · [Privacy limits](SECURITY.md)

[![Checks](https://github.com/RChefo/LogVeil/actions/workflows/checks.yml/badge.svg?branch=main)](https://github.com/RChefo/LogVeil/actions/workflows/checks.yml) [![Website](https://github.com/RChefo/LogVeil/actions/workflows/pages.yml/badge.svg?branch=main)](https://rchefo.github.io/LogVeil/) [![Preview version](https://img.shields.io/badge/preview-v0.1.0--rc.4-3a5c4b)](https://github.com/RChefo/LogVeil/releases)

> **Public preview · 0.1.0-rc.4** · For evaluation and developer feedback. Use the [GitHub prerelease files](https://github.com/RChefo/LogVeil/releases) or build from source. The unscoped npm and PyPI packages called logveil are unrelated. Licensed under [MIT](LICENSE-MIT) OR [Apache-2.0](LICENSE-APACHE).

## Quick start

For a prebuilt CLI, [verify and extract the archive](INSTALL.md) for your system. Run `./logveil redact events.ndjson -c logveil.toml` in the extracted folder. On Windows use `.\logveil.exe`.

To build from source with stable Rust and the native toolchain, run from the repository root.

```sh
cd crates/logveil-cli
cargo install --locked --path .
cd ../../examples
logveil redact -c logveil.toml events.ndjson
cd ..
```

The example uses strict mode and removes `env.DEMO_SECRET` by an explicit rule. Without `-c` the CLI defaults to standard mode. For a new policy, run `logveil init` and `logveil validate-config` in the project root. Apply it with `logveil redact -c logveil.toml` and stream NDJSON through stdin. Use `--format json` for a multiline document, `--output clean.ndjson` for a new file and `--stats` for counts on stderr.

### Before

```json
{
  "username": "RChefo",
  "email": "demo@example.invalid",
  "password": "DEMO_PASSWORD",
  "authorization": "DEMO_TOKEN",
  "status": 200
}
```

### After · standard mode

```json
{
  "username": "RChefo",
  "email": "d***@example.invalid",
  "password": "[REDACTED]",
  "authorization": "[REDACTED]",
  "status": 200
}
```

## Choose a policy

| Profile | Behavior |
| --- | --- |
| Standard | Full replacement for known fields, partial email masking |
| Strict | Full replacement for all built-in fields |
| Custom | Only explicitly selected fields and rules |

Known names include API keys, headers, tokens, session IDs, identifiers, phone numbers, IP addresses, payment cards, connection strings and private keys. Field matching ignores case and common separators. Rules work across nested objects, arrays and Unicode text. Explicit rules can override defaults. [Full selector semantics and limits](docs/api.md).

```toml
[redaction]
mode = "strict"
fields = ["internal_id"]

[[redaction.rules]]
path = "env.DEMO_SECRET"
action = { type = "remove" }

[[redaction.rules]]
path = "users.*.customer_ref"
action = { type = "mask", keep_start = 0, keep_end = 2 }
```

See [TOML](examples/logveil.toml) and [JSON](examples/logveil.json). A matched parent covers the entire subtree. Guardrails reject malformed records, duplicate keys, invalid options, disabled redaction and telemetry.

## Use as a library

### Rust

Point a Cargo path dependency at [logveil-core](crates/logveil-core). Compile once and reuse across threads. For asynchronous processing, reuse a single [Processor](docs/runtime.md) per policy. Clones share four workers by default.

```rust
use logveil_core::Redactor;

fn main() -> Result<(), logveil_core::Error> {
    let engine = Redactor::default();
    let result = engine.redact_json(br#"{"password":"DEMO","status":200}"#)?;
    println!("{}", result.output);
    Ok(())
}
```

### JavaScript and TypeScript

For the verified archive run `npm install --offline --ignore-scripts ./rchefo-logveil-0.1.0-rc.4.tgz`. From this checkout run `npm ci` and `npm run build:sdk` first. The local npm workspace resolves the import. For a separate app on the same machine install the built local folder using its absolute path.

```ts
import { createRedactor } from "@rchefo/logveil"

const redact = createRedactor({ mode: "strict", fields: ["internal_id"] })
const clean = redact({ username: "RChefo", password: "DEMO_PASSWORD" })
console.log(clean)
```

Use `redact.json(text)` for raw JSON. Catch failures and drop the failed event. Never log the source as a fallback. [Express, Fastify, NestJS, Pino, Winston, tracing and Python logging recipes](docs/integrations.md).

### Python

[Install the matching wheel](INSTALL.md) or [build from source](docs/python.md). Python defaults to strict for compatibility. The native binding has no CLI dependency.

```python
from logveil_sdk import Redactor

redact = Redactor(mode="strict")
clean = redact({"status": 200, "password": "DEMO"})
assert clean == {"status": 200, "password": "[REDACTED]"}
```

[Ten standalone consumers](examples/standalone/README.md) include minimal installation tests for the SDKs and frameworks.

## Build the workspace

Use a recent stable Rust toolchain with the platform linker, Node.js 22.13+ or 24 LTS and npm. The WebAssembly build uses a locked local generator. The CLI alone requires only Rust and native build tools.

```sh
cargo build --locked --release -p logveil-cli
rustup target add wasm32-unknown-unknown
npm ci
npm run build:sdk
npm run build:wasm
npm run build:web
npm run preview
```

Open the loopback URL printed by Vite. Use `#/docs`, `#/benchmarks` or `#/playground`. Run `npm run dev` during development. Rebuild the SDK and WebAssembly after Rust changes. Run `node examples/node.mjs` or `cargo run -p logveil-core --example tracing` for terminal examples.

![Live local playground](docs/phase6/screens/playground.png)

[Homepage](docs/phase6/screens/desktop.png) · [Mobile output](docs/phase6/screens/mobile.png) · [Tablet docs](docs/phase6/screens/tablet.png) · [Measurements](docs/phase6/screens/measurements.png)

## Choose an integration

| Surface | Engine connection | Best fit |
| --- | --- | --- |
| [Rust](docs/api.md) | In process, compiled policy | Typed events, raw JSON, buffer reuse |
| [Async Rust](docs/runtime.md) | Fixed workers with Tokio backpressure | Ordered batches, live updates, graceful drain |
| CLI | Bounded reader and writer | Files, pipes and NDJSON |
| [Node and TypeScript](packages/typescript) | N-API | Objects, raw JSON, async iterables |
| [Python](docs/python.md) | PyO3 | Batch processing and logging |
| [Go](integrations/go/README.md) and [Java](integrations/java/README.md) | Persistent CLI process | Compact JSON with per-call deadlines |
| [Spring Boot](integrations/java/README.md#spring-boot) | Managed Java client | Inject a shared policy client |
| [OpenTelemetry](integrations/opentelemetry/README.md) | Python SDK exporter | Structured log projection |
| [Docker](integrations/docker/README.md) | Native, non-root scratch image | Read-only pipelines |
| [GitHub Actions](integrations/action/README.md) | Local WebAssembly | Process workspace files before downstream steps |
| [VS Code](extensions/vscode/README.md) and browser | Local WebAssembly | Preview, compare, copy and export |

Start with [ten editable strict presets](presets/README.md) for APIs, identity, web, cloud, financial, healthcare and other event schemas. Test the exact fields your application emits. A preset cannot establish compliance.

## Architecture and performance

[Configuration](crates/logveil-config) compiles TOML or JSON into an immutable [redactor](crates/logveil-core). Raw JSON takes a single validation and serialization pass. The value API returns a new tree. The optional [runtime](crates/logveil-runtime) adds concurrency without pulling Tokio into the CLI. [Architecture decisions](ARCHITECTURE.md).

On Windows x64 the [Rust 1.100.1 build](benchmarks/phase6/rust1100/rates.csv) measured **1,431,754 flat and 598,059 nested records/s** for RC4. Each figure is the median of twelve processes on one pinned Ryzen 7 5700X thread with one million synthetic records per process. The difference from RC3 was below 1% in this comparison. Earlier binaries still measured 2–5% slower on RC4. [See how the build path and compiler affected the comparison](docs/phase6/PERFORMANCE.md).

## Platform validation

The Checks badge shows the latest manual Checks run on main. For a complete result, open the run and confirm that all six native jobs, both container jobs, the browser suite and distribution verification passed at the same revision.

[All six earlier RC4 CLI and Node packages](https://github.com/RChefo/LogVeil/actions/runs/51564890341) ran from fresh archives on standard GitHub-hosted runners. The [archive inventory](docs/phase5/native.json) records native targets, toolchains and unsigned digests. These earlier runs document platform coverage. The [release notes](https://github.com/RChefo/LogVeil/releases) identify the exact release run.

| Native runner | x64 | ARM64 |
| --- | --- | --- |
| Windows | [Server 2025](https://github.com/RChefo/LogVeil/actions/runs/51564890341/job/159368907592) | [Windows 11](https://github.com/RChefo/LogVeil/actions/runs/51564890341/job/159368907465) |
| Linux | [Ubuntu 24.04](https://github.com/RChefo/LogVeil/actions/runs/51564890341/job/159368906979) | [Ubuntu 24.04](https://github.com/RChefo/LogVeil/actions/runs/51564890341/job/159368907385) |
| macOS | [Intel](https://github.com/RChefo/LogVeil/actions/runs/51564890341/job/159368907411) | [Apple Silicon](https://github.com/RChefo/LogVeil/actions/runs/51564890341/job/159368907343) |

The table links to the original RC4 archive tests. The consolidated workflow now targets the standard macos-latest image for Apple Silicon and checks the native architecture. [Earlier verification and capacity limits](docs/phase5/REVIEW.md) · [Dependency review](docs/phase6/DEPENDENCIES.md) · [Signing and distribution gates](docs/release.md).

## Limits

Matching is based on field names. Unknown aliases, free-form text, embedded JSON strings, object keys and unmarked environment values may contain sensitive data. Email masking reveals a domain. Use strict mode and review any overrides. Default limits are 1 MiB per record and 64 containers. A JSON file is one document. NDJSON streams one event at a time. Earlier processed records can remain after failure. [Read the privacy boundary](SECURITY.md) before integration.

## Contribute

See [contributing](CONTRIBUTING.md), [roadmap](ROADMAP.md), [community guidelines](CODE_OF_CONDUCT.md) and [changelog](CHANGELOG.md). Use synthetic fixtures only. Choose [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE). Dependency licenses remain in force.
