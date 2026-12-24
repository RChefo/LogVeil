<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/readme/veil-dark.webp">
  <img src="docs/readme/veil-light.webp" width="100%" alt="LogVeil. Keep the logs. Veil the secrets.">
</picture>

<p align="center">
  <a href="https://rchefo.github.io/LogVeil/"><strong>Website</strong></a> &nbsp;·&nbsp;
  <a href="https://rchefo.github.io/LogVeil/#/playground"><strong>Playground</strong></a> &nbsp;·&nbsp;
  <a href="#install"><strong>Install</strong></a> &nbsp;·&nbsp;
  <a href="https://rchefo.github.io/LogVeil/#/docs"><strong>Docs</strong></a>
</p>

<p align="center">
  <a href="https://github.com/RChefo/LogVeil/actions/workflows/checks.yml"><img src="https://github.com/RChefo/LogVeil/actions/workflows/checks.yml/badge.svg?branch=main" alt="Latest manual Checks run on main"></a>
  <a href="https://github.com/RChefo/LogVeil/releases/tag/v0.1.0-rc.4"><img src="docs/readme/preview.svg" alt="Public preview v0.1.0-rc.4"></a>
</p>

**LogVeil redacts sensitive fields before JSON reaches your logs.** Keep the event name, status and timing you need to debug a request. Mask an email, replace a token or remove a field entirely. One Rust engine applies your policy locally, with no telemetry.

<a href="https://rchefo.github.io/LogVeil/#/playground">
  <picture>
    <source media="(max-width: 600px)" srcset="docs/readme/login.webp">
    <source media="(prefers-reduced-motion: reduce)" srcset="docs/readme/profiles.webp">
    <img src="docs/readme/profiles.gif" width="100%" alt="A login event before and after redaction. Standard masks the email and replaces the token. Strict replaces both. A custom rule removes email. The login event and status 200 stay intact.">
  </picture>
</a>

<p align="center">
  <a href="https://rchefo.github.io/LogVeil/#/playground"><strong>Try it →</strong></a> ·
  <a href="docs/readme/README.md">Tour</a> ·
  <a href="#use-an-sdk">SDKs</a> ·
  <a href="#performance">Benchmarks</a> ·
  <a href="#privacy-limits">Limits</a>
</p>

## Why LogVeil?

- **Keep context.** Match keys across objects and arrays, or target a path like `users.*.email`. Matching handles Unicode, case differences and common separators.
- **Share one policy.** Compile TOML or JSON once. Reuse rules across a service, a pipeline, the browser and your editor.
- **Handle failures explicitly.** Malformed JSON, duplicate keys and invalid policies produce errors. Drop the failed event. Never log the original as a fallback.

## Install

**[0.1.0-rc.4](https://github.com/RChefo/LogVeil/releases/tag/v0.1.0-rc.4) is a public preview** for evaluation and feedback. Start with synthetic events. [Verify the signed downloads](INSTALL.md) before running them. Unscoped packages named `logveil` on npm and PyPI belong to other projects.

### One event with Docker

[![GHCR 0.1.0-rc.4](docs/readme/ghcr.svg)](https://github.com/RChefo/LogVeil/pkgs/container/logveil)

Run in a POSIX shell with Linux containers on x64 or ARM64. The image reads NDJSON from stdin in strict mode.

```sh
printf '%s\n' '{"event":"login","token":"DEMO","status":200}' | \
  docker run --rm -i --read-only --network none --cap-drop ALL ghcr.io/rchefo/logveil:0.1.0-rc.4
```

```text
{"event":"login","token":"[REDACTED]","status":200}
```

### Native CLI

[Download the CLI](https://github.com/RChefo/LogVeil/releases/tag/v0.1.0-rc.4) for your system or run the first command from the source checkout. With `logveil` on your PATH, pipe in NDJSON or pass a file.

```sh
cargo install --locked --path crates/logveil-cli
logveil redact examples/events.ndjson --profile strict --stats
```

Use `--format json` for one multiline document. Use `--output clean.ndjson` for a new file. Counts go to stderr.

<details>
<summary><strong>Compare the same login event in standard mode</strong></summary>

Input

```json
{
  "event": "login",
  "email": "demo@example.invalid",
  "token": "DEMO_TOKEN",
  "status": 200
}
```

Output

```json
{
  "event": "login",
  "email": "d***@example.invalid",
  "token": "[REDACTED]",
  "status": 200
}
```

</details>

## Use an SDK

[![Rust 1.88 or newer](docs/readme/rust.svg)](Cargo.toml) [![SDK documentation for RC4](docs/readme/docs.svg)](https://rchefo.github.io/LogVeil/#/docs/sdk)

Open a language below. The install commands use the [verified RC4 files](INSTALL.md). See [ten standalone examples](examples/standalone/README.md) for working applications.

<details>
<summary><strong>Rust</strong> · compile once and share across threads</summary>

Point a Cargo path dependency at `crates/logveil-core` in the verified source. The default redactor uses standard mode.

```rust
use logveil_core::Redactor;

fn main() -> Result<(), logveil_core::Error> {
    let redact = Redactor::default();
    let event = br#"{"token":"DEMO","status":200}"#;
    let report = redact.redact_json(event)?;
    println!("{}", report.output);
    Ok(())
}
```

[Core API](docs/api.md) · [Bounded Tokio processing and hot reload](docs/runtime.md)

</details>

<details>
<summary><strong>Node.js and TypeScript</strong> · native bindings for six targets</summary>

In a Node.js 22.13+ project, install the scoped archive.

```sh
npm install --offline --ignore-scripts ./rchefo-logveil-0.1.0-rc.4.tgz
```

```ts
import { createRedactor } from "@rchefo/logveil"

const redact = createRedactor({ mode: "strict" })
const clean = redact({ token: "DEMO", status: 200 })
console.log(clean)
```

Use `redact.json(text)` for raw JSON. See [Express, Fastify, NestJS, Pino and Winston](docs/integrations.md).

</details>

<details>
<summary><strong>Python</strong> · native wheels and structured logging</summary>

In a CPython 3.10+ virtual environment, place the matching wheel in `wheels/`.

```sh
python -m pip install --no-index --find-links ./wheels logveil-sdk==0.1.0rc4
```

```python
from logveil_sdk import Redactor

redact = Redactor(mode="strict")
clean = redact({"token": "DEMO", "status": 200})
assert clean == {"token": "[REDACTED]", "status": 200}
```

[Batch, stream and logging APIs](docs/python.md) · [OpenTelemetry exporter](integrations/opentelemetry/README.md)

</details>

<details>
<summary><strong>WebAssembly</strong> · browser and Node.js modules</summary>

```sh
npm install --offline --ignore-scripts ./rchefo-logveil-wasm-0.1.0-rc.4.tgz
```

Initialize the module once, construct an `Engine` with a JSON policy and call `free()` when done. [Executable example](scripts/check_packaged.mjs) · [Browser playground](https://rchefo.github.io/LogVeil/#/playground)

</details>

## Choose a policy

| Profile | What happens to a matched value |
| --- | --- |
| Standard | Masks email, replaces other built-in fields. The CLI default. |
| Strict | Replaces all built-in fields, including email. The Python default. |
| Custom | Applies only the fields and rules you specify. |

Explicit rules can override any profile. This strict policy removes a marked environment value and keeps only the last two characters of each customer reference.

```toml
[redaction]
mode = "strict"

[[redaction.rules]]
path = "env.DEMO_SECRET"
action = { type = "remove" }

[[redaction.rules]]
path = "users.*.customer_ref"
action = { type = "mask", keep_start = 0, keep_end = 2 }
```

Save as `logveil.toml`, run `logveil validate-config` and apply with `logveil redact -c logveil.toml`. Explore [ten presets](presets/README.md), [custom replacements](docs/api.md) and [matching rules](https://rchefo.github.io/LogVeil/#/docs/rules).

## VS Code and Chefo IDE

[Install the verified VSIX](extensions/vscode/README.md), select JSON or NDJSON and run **LogVeil: Compare Selection with Redacted Output**. Compare shows the original beside a read-only result. Copy the processed output or export to a new file.

[![Actual VS Code comparison of ten NDJSON events. Email, token and session ID change while status and timing stay visible.](docs/readme/vscode.webp)](docs/readme/README.md#editors)

[Chefo IDE capture](docs/readme/README.md#editors) · [Editor limits and clearing previews](extensions/vscode/README.md)

## Architecture and integrations

![Input validation, local Rust policy and output handling. Only successfully processed events go to the sink.](docs/readme/flow.svg)

The [core](ARCHITECTURE.md) validates and writes raw JSON in one pass. The optional async runtime adds ordered batches, backpressure and atomic policy changes. Rejected updates leave the last valid policy active.

| Application | Integration |
| --- | --- |
| Rust services | [Tracing](docs/integrations.md) · [Tokio](docs/runtime.md) |
| Web servers | [Express, Fastify and NestJS](docs/integrations.md) |
| Log exporters | [Pino, Winston and Python logging](docs/integrations.md) · [OpenTelemetry](integrations/opentelemetry/README.md) |
| Persistent clients | [Go](integrations/go/README.md) · [Java and Spring Boot](integrations/java/README.md) |
| Pipelines | [Docker](integrations/docker/README.md) · [GitHub Action](integrations/action/README.md) |

## Performance

[![Median RC4 Rust throughput of 1,431,754 flat or 598,059 nested events per second on one thread.](docs/readme/throughput.svg)](https://rchefo.github.io/LogVeil/#/benchmarks)

[Controlled RC4 rebuild](docs/phase6/PERFORMANCE.md) · Windows x64 · Ryzen 7 5700X · Rust 1.100.1. Each point is the median of 12 fresh processes, each handling one million synthetic records after warm-up. These figures measure the core at `32bb422`. I/O, bindings and real event shapes change throughput.

[Interactive benchmarks](https://rchefo.github.io/LogVeil/#/benchmarks) · [Raw results](benchmarks/phase6/rust1100/rates.csv) · [Reproduction guide](BENCHMARKS.md)

## Platform verification

[![Six native targets](docs/readme/platforms.svg)](https://github.com/RChefo/LogVeil/actions/runs/51593938824/attempts/3) [![RC4 Rust workspace line coverage on Windows x64, 95.54 percent](docs/readme/coverage.svg)](docs/readme/rust-coverage.json)

All ten [release checks](https://github.com/RChefo/LogVeil/actions/runs/51593938824/attempts/3) passed at [8e3e29a](https://github.com/RChefo/LogVeil/commit/8e3e29aaa046f297e82681d24a986c375011a573). The coverage sample includes 1,242 of 1,300 instrumented Rust lines on Windows x64. It excludes other languages and native binding crates.

| Native CI | x64 | ARM64 |
| --- | --- | --- |
| Windows | [Server 2025](https://github.com/RChefo/LogVeil/actions/runs/51593938824/job/159498309017) | [Windows 11](https://github.com/RChefo/LogVeil/actions/runs/51593938824/job/159498248337) |
| Linux | [Ubuntu 24.04](https://github.com/RChefo/LogVeil/actions/runs/51593938824/job/159498341908) | [Ubuntu 24.04](https://github.com/RChefo/LogVeil/actions/runs/51593938824/job/159498325010) |
| macOS | [Intel](https://github.com/RChefo/LogVeil/actions/runs/51593938824/job/159498300573) | [Apple Silicon](https://github.com/RChefo/LogVeil/actions/runs/51593938824/job/159498246360) |

## Privacy limits

Field names drive matching. **Unknown aliases, free text, keys, embedded JSON strings and unmarked environment values can pass through.** Standard email masking exposes the domain. Start with strict mode, review overrides and test the exact schema you emit.

The default limit is 1 MiB per record and 64 nested containers. Earlier successful NDJSON records can remain after a later failure. [Review the privacy boundary](SECURITY.md) before integrating. This preview carries no production or compliance guarantee.

## Build the workspace

<details>
<summary><strong>Run the SDKs and website from source</strong></summary>

Use recent stable Rust, native build tools, Node.js 22.13+ and npm from the repository root.

```sh
cargo build --locked --release -p logveil-cli
rustup target add wasm32-unknown-unknown
npm ci
npm run build:sdk
npm run build:wasm
npm run build:web
npm run preview
```

Open the loopback URL printed by Vite. Run `node examples/node.mjs` or `cargo run -p logveil-core --example tracing` to exercise the native integrations.

</details>

## Contribute

Found an unexpected match? [Open an issue](https://github.com/RChefo/LogVeil/issues) with a **synthetic** reproduction. Report security concerns [privately](SECURITY.md#report-privately). The preview is in feature freeze. Feedback on compatibility, privacy and packaging is especially useful.

[Contributing](CONTRIBUTING.md) · [Roadmap](ROADMAP.md) · [Releases](https://github.com/RChefo/LogVeil/releases) · [Changelog](CHANGELOG.md) · [Community guidelines](CODE_OF_CONDUCT.md)

[![MIT OR Apache-2.0](docs/readme/license.svg)](LICENSE)

Maintained by [RChefo](https://github.com/RChefo). Choose [MIT](LICENSE-MIT) or [Apache-2.0](LICENSE-APACHE). Third-party terms still apply.
