# LogVeil 0.1.0-rc.1 · local delivery

> Historical record for the private rc.1 archives. The [Phase 2 report](phase2/REPORT.md) supersedes the build instructions and results here. The licensing discussion here is historical. Use the [native Python guide](python.md) for the current tree.

23 December 2026 · RChefo · Windows x64 development host

## Executive summary

LogVeil is an unpublished, locally verified release candidate for field-based JSON filtering. The Rust implementation is shared by the CLI, Node addon and browser. Use it for controlled evaluation with synthetic events. Keep public distribution and production rollout on hold pending independent review, actual macOS testing and package namespace decisions. There is no hosted service.

## What works

- Standard, strict and custom profiles. TOML, JSON and programmatic settings. Global case-insensitive fields, anchored paths, wildcard segments, arrays and Unicode. Full replacement, email or partial masking, removal and custom text.
- Bounded NDJSON processing with synchronous backpressure, capped JSON documents, safe diagnostic categories, exclusive output creation and opt-in statistics. No raw error fallback.
- Native Node-API class, typed JS facade, WebAssembly interface, offline-capable browser session, accessible editor, local examples and copy/download controls.
- Original folded mark, responsive site, six documentation topics, actual benchmark page, two themes, contributor documentation, issue forms and manual artifact staging.

## Code map and design

| Location | Role |
| --- | --- |
| crates/logveil-core | Immutable compiled policies, Serde visitor, private trees, static errors and counters |
| crates/logveil-config | Validated TOML and JSON configuration |
| crates/logveil-cli | clap, bounded readers and writers, status codes |
| crates/logveil-node and packages/typescript | napi-rs and typed object or raw JSON API |
| crates/logveil-wasm | wasm-bindgen exports and per-record statistics |
| packages/python | Standard-library logging adapter using the strict CLI |
| apps/web | React, Vite, TypeScript, CodeMirror, local fonts, SVG and CSS |
| tests and examples | Cross-runtime vectors, framework adapters, browser tests and synthetic examples |
| benchmarks | Input fixtures, Rust companion scripts and measurements |
| docs and .github | Product documentation, art, screenshots, checks, maintenance and release templates |

The [architecture](../ARCHITECTURE.md) chooses a complete, bounded per-record tree so malformed tails cannot be emitted as raw output. Blocking writes avoid unbounded queues. The [research notes](research.md) compare other tools and record namespace checks. The [API guide](api.md) details ordering, error behavior and configuration. Source, packaging and workflow changes remain local. No commit, push, public repository, deployment or registry publication was made.

## Installation and operation

Follow the [workspace setup](../README.md#build-the-workspace) to build all components. Local Windows users with the release binary can run `.\target\release\logveil.exe redact examples/events.ndjson --config examples/logveil.toml --stats` immediately. The local Windows archive also includes the host-specific sdk directory. Install it from a trusted local path. Registry packages named logveil belong to other projects.

| Component | Command from the source root |
| --- | --- |
| Native CLI | `cargo run --locked -p logveil-cli -- --help` |
| Rust API and tracing | `cargo run -p logveil-core --example tracing` |
| Generated Rust documentation | `cargo doc --no-deps --workspace` |
| Node SDK | `npm run build:sdk` then `node examples/node.mjs` |
| Frameworks | `npm ci --prefix examples/integrations` then `npm test --prefix examples/integrations` |
| Python | Set LOGVEIL_BIN and PYTHONPATH as in [integrations](integrations.md), then `python examples/logging_example.py` |
| WASM | `npm run build:wasm` then `npm run test:wasm` |
| Site, docs and live playground | `npm run dev` or `npm run build:web` then `npm run preview` |
| Performance | `cargo bench -p logveil-core --bench records` and the [host commands](../BENCHMARKS.md#reproduce) |
| Native candidate | `npm run stage` after release CLI and SDK builds |

## Verification

| Area | Observed result |
| --- | --- |
| Rust on Windows 11 | 25 unit, integration and property tests plus one doctest passed |
| Linux x86_64 musl on WSL2 | Same 25 native tests passed, CLI integration suite exercised the release binary |
| macOS | cargo check passed for CLI on aarch64 and x86_64 targets. Neither native linking nor runtime was verified. |
| Node 24.19.0 | 4 SDK tests plus a separate strict TypeScript consumer using the unpacked addon passed |
| WASM | 2 test groups passed against generated bindings. Five shared vectors agreed across all three implementations. |
| Frameworks and logging | 5 tests across Express, Fastify, NestJS, Pino and Winston, 3 Python tests, tracing example passed |
| Browser | 10 Playwright tests passed in local Chrome. axe scans covered four routes in both themes. Checked keyboard interaction, five viewport widths, offline editing, reload behavior, no network requests while editing, invalid input, load failure and sanitized copy/download. |
| Tooling | cargo fmt, clippy with warnings denied, cargo doc, clean npm ci, TypeScript checks, ESLint, Vite production build and local link/YAML checks passed |
| Packaging | Fresh offline CLI install, Windows extraction, example processing and local Node consumer passed. GitHub Actions have not run. |

The test count by platform includes overlapping suites. Automated accessibility checks do not replace testing with assistive technologies. No independent security or compliance assessment has been completed.

## Performance

The first million-record measurement rose from 321,871 to 518,875 flat records/s and from 152,947 to 177,101 nested records/s after borrowing canonical ASCII field names. The final rerun measured 409,320 flat and 177,900 nested records/s. The variation in flat throughput warrants repeated controlled profiling. In that rerun, the 134 MB CLI stream took 2.072 seconds with a sampled peak of 4.96 MiB. Headless Chrome processed 423,729 flat records/s in the WASM-only loop. See [distributions and raw results](../BENCHMARKS.md).

## Screenshots

[Home](screenshots/home.png) · [Dark home](screenshots/dark.png) · [Mobile](screenshots/mobile.png) · [Docs](screenshots/docs.png) · [Performance](screenshots/benchmarks.png) · [Mobile playground](screenshots/mobile-playground.png) · [Brand studies](brand/README.md)

![Local playground](screenshots/playground.png)

## Remaining work and readiness

Field-based matching cannot discover all secrets. Unknown fields and free text may pass. Standard masking reveals email domains. Exact large numeric identifiers should use strings. The CLI can leave earlier successful lines after a later failure. The browser preview is limited to one 64 KiB JSON document. Python creates a subprocess per event. The SDK needs host-native packaging for distribution.

Keep the MIT-licensed candidate private during evaluation. Resolve the [npm, PyPI and GitHub conflicts](research.md), confirm private reporting, run CI on real runners, test more browsers and screen readers, review dependencies and privacy independently, and decide on signing and release provenance. Consider a CLI preview first, followed by separately approved SDK and website distribution. [Release checklist](release.md).
