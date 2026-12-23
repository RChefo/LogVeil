# Design research · 2026-12-23

LogVeil is the approved identity. The [current package decisions](release.md) supersede these historical findings.

## Name check

Public, unauthenticated reads before implementation. HTTP 404 indicates no public result at check time. It cannot reserve a name, establish rights or detect private repositories.

| Registry | Observed result | Consequence |
| --- | --- | --- |
| [GitHub search](https://api.github.com/search/repositories?q=logveil+in:name) | 15 hits, 14 exact case-insensitive matches, including [piyuq11/logveil](https://github.com/piyuq11/logveil). [RChefo/LogVeil](https://api.github.com/repos/RChefo/LogVeil) returned 404 | Preserve proposed owner and name locally. Expect search ambiguity. |
| [crates.io](https://crates.io/api/v1/crates/logveil) | logveil, [logveil-core](https://crates.io/api/v1/crates/logveil-core) and [logveil-cli](https://crates.io/api/v1/crates/logveil-cli) returned 404 | Recheck all intended crate names before release. |
| [npm registry](https://registry.npmjs.org/logveil) | logveil 1.2.3 already masks private data | High confusion risk. Use a private workspace and local file installs only. Investigate an owner-controlled scope before release. |
| [PyPI](https://pypi.org/project/logveil/) | Existing decorator-based Python logging library | Keep the example local. Do not distribute under this name. |

## Existing tools and transfer decisions

- [Pino](https://github.com/pinojs/pino/blob/main/docs/redaction.md) offers case-sensitive paths, wildcard matching, custom censoring and removal. Its documentation reports about 2% overhead against JSON.stringify in one explicit-path scenario and substantially higher cost for a wildcard case. Those are author observations on other workloads. Measure our own full pipeline separately. Normalize field names, compile once and make paths opt-in.
- [fast-redact](https://github.com/davidmarkclements/fast-redact) trades transient mutations and restoration for speed. Avoid that contract across FFI. Own the parsed tree, returning a new object even on successful no-match events. Never evaluate configuration as code.
- [structlog](https://www.structlog.org/en/stable/processors.html) composes processors on event dictionaries before rendering. Redact before formatting or queueing. Free text cannot recover field boundaries. Its pipeline documentation supplies no directly comparable latency.
- [Rust redact](https://docs.rs/redact/latest/redact/) wraps secrets at the type level to prevent debug exposure. Useful alongside runtime key matching for dynamic logs. Keep payloads out of errors and Debug implementations.
- [OWASP logging guidance](https://cheatsheetseries.owasp.org/cheatsheets/Logging_Cheat_Sheet.html) informs the defaults. Select fields at the source, minimize retention and test failure paths. Never treat a denylist as proof of anonymity.

## Technical choices

[serde_json](https://docs.rs/serde_json/) handles untyped trees across native and wasm. A streaming token rewriter could avoid tree allocation but must still buffer output until the record validates, including nested removal and malformed tails. [simd-json](https://docs.rs/simd-json/) is a possible later native experiment with different input ownership and platform costs. For the first version prefer a single bounded tree per record. Compare field lookup costs empirically.

Use [TOML](https://docs.rs/toml/) at the file boundary, [clap](https://docs.rs/clap/) for CLI parsing with sanitized errors, [napi-rs](https://docs.rs/napi/) for an in-process Node class and [wasm-bindgen](https://wasm-bindgen.github.io/wasm-bindgen/) for browser glue. Avoid separate rule interpreters in JS and Rust. [Proptest](https://docs.rs/proptest/) exercises invariants beyond curated fixtures. A deterministic Rust bench binary can report individual latency quantiles alongside OS process metrics.

[MIT](https://opensource.org/license/mit) keeps reuse straightforward for distributed libraries and applications with a short required notice. Review bundled dependency notices separately.
