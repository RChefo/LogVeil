# LogVeil API reference

For installation use the [private candidate guide](phase4/INSTALL.md). For asynchronous processing see [Tokio, cancellation and atomic updates](runtime.md). Browse [policy presets](../presets/README.md) and [integrations](integrations.md) for wrapper-specific limits.

## Rust

Add a local path dependency on `crates/logveil-core`. For typed file settings also add `crates/logveil-config`. Generate local Rustdoc with `cargo doc --workspace --no-deps`.

```rust
use logveil_core::{Limits, Mode, Policy, Redactor};

fn event(bytes: &[u8]) -> Result<String, logveil_core::Error> {
    let engine = Redactor::new(
        Policy { mode: Mode::Strict, fields: vec!["internal_id".into()], ..Policy::default() },
        Limits::default(),
    )?;
    Ok(engine.redact_json(bytes)?.output)
}
```

For high throughput construct the immutable engine once and share a reference or Arc. No synchronization is required between calls. `Redactor::default()` builds standard settings. `redact_json(&[u8])` returns compact JSON text. `redact(&serde_json::Value)` checks compact input size, clones the tree and returns a new Value. Both return Result with the following report on success.

| Field | Meaning |
| --- | --- |
| output | Sanitized string or Value, still subject to field matching limits |
| matched | Number of selected object properties, including already-masked values |
| changed | Properties replaced with a different value or removed |
| removed | Subset of changed properties deleted |

Report Debug prints counts only. Failures use fixed Error variants. The original event, clean output and third-party serialization errors remain the caller's responsibility. For settings call `Config::from_toml(bytes)?.compile()?` or `Config::from_json(bytes)?.compile()?`. Parsing checks structure, compilation validates policy. The TOML feature is optional.

### Reuse, streams and batches

- `redact_into(input, &mut Vec<u8>)` clears the logical output on every error and returns ProcessingStats on success. Memory is reusable and is not securely erased.
- `redact_batch(records, BatchLimits::default())` accepts an iterator of byte-like records and returns a vector of compact strings and aggregate statistics. A failure discards the batch. Limits default to 4,096 records and 16 MiB each for accumulated input and output. Valid ranges are 1–65,536 records and 1–268,435,456 bytes. A single temporary record and allocator overhead can exceed the batch budget. An invalid bound fails before iteration.
- `redact_ndjson(reader, writer, live)` consumes BufRead and Write. Set live to flush before reading the next line. PipelineError includes a one-based record or physical line and a Record, BatchLimit or Io failure. A failed stream can retain earlier clean writes.
- ProcessingStats includes records, input_bytes, output_bytes, matched, changed and removed. JSON byte counts exclude line framing. Counters merge with saturating addition. No names, paths or payloads are collected.

## Node.js and TypeScript

The local ESM import and CommonJS require both expose createRedactor and LogVeilError. The native addon must match the host OS and CPU. The synchronous function blocks the event loop during each call. Keep events small or move large streams to the CLI.

```ts
import { createRedactor, type Options } from "@rchefo/logveil"

const options: Options = {
  mode: "strict",
  fields: ["internal_id"],
  rules: [
    { path: "users.*.id", action: { type: "mask", keep_start: 1, keep_end: 2 } },
    { field: "debug", action: { type: "remove" } }
  ],
  limits: { max_depth: 32, max_record_size: 262144 }
}
const redact = createRedactor(options)
const result = redact({ users: [{ id: "user_001" }] })
const text = redact.json('{"token":"DEMO"}')
```

Objects must contain plain JSON data. Output is a new Event because rules may change types or remove keys. Enumerable own string keys are processed. Functions, accessors, cycles, sparse arrays, non-finite numbers, BigInt and nonplain objects are unsupported. Avoid proxies and application instances. All failures throw a static LogVeilError with code CONFIG or RECORD. The raw string method avoids rebuilding a JS tree.

Use `redact.report(text)` for a compact string and counts in `{ output, stats }`. Byte fields are inputBytes and outputBytes. `redact.batchJson(texts, {maxRecords, maxBytes})` returns a Report of strings. `redact.batch(events)` returns fresh objects. `for await (const clean of redact.stream(events))` pulls one item per iteration. The shared batch limits above also apply here. Detecting an overlong iterable can consume one extra element. No partial batch is returned. [Type declarations and implementation](../packages/typescript/src/index.ts).

## Python

See the [native SDK reference](python.md). Python constructor defaults to strict for compatibility. Explicit policies and configuration documents have the same behavior across languages.

## Configuration and selector order

[Equivalent TOML](../examples/logveil.toml) and [JSON](../examples/logveil.json) examples. The file envelope has redaction, limits and privacy sections. SDK options flatten the redaction section and accept a limits object. The CLI only loads a file when requested. validate-config defaults to logveil.toml. Config input is capped at 65,536 bytes.

| Setting | Default | Accepted values |
| --- | --- | --- |
| redaction.enabled | true | Only true. Reject disabling to prevent accidental pass-through. |
| redaction.mode | standard | standard, strict or custom |
| redaction.replacement | [REDACTED] | 1–256 UTF-8 bytes of nonblank text without control characters |
| redaction.fields | empty | Global names receiving complete replacement |
| redaction.rules | empty | Ordered rule objects. Combined rule and field limit 256 |
| limits.max_depth | 64 | 1–96 containers including the root |
| limits.max_record_size | 1048576 | 1–16777216 input bytes |
| privacy.telemetry | false | Only false |

- Standard covers passwords, API keys, authorization headers, session IDs, tokens, cookies, contact and identity fields, IPs, card details, database strings and private keys. Email and emailAddress use partial masking. [Exact normalized names](../crates/logveil-core/src/policy.rs) define coverage. Strict applies full replacement to every built-in. Custom has **no defaults** and requires at least one selector.
- Field comparison lowercases Unicode scalar values and ignores ASCII spaces, underscores and hyphens. This can merge distinct names. There is no Unicode normalization, locale-specific case folding, substring search or recursive wildcard.
- Each rule has exactly one selector, field or path, and an action. A field is global. A path begins at the root, uses dots between levels and consumes object keys and zero-based array indices. A star matches one intermediate segment. A final property name is required. Use field for a literal dot. Use paths like `env.DEMO_SECRET` to select sensitive environment values. No environment is read automatically.
- **First matching path** takes precedence over explicit field rules, then additional fields, then profile defaults. A selected parent replaces or removes the whole subtree. Duplicate normalized rule selectors are rejected. Preserve declaration order when mixing exact and wildcard paths.

| Action type | Parameters | Result |
| --- | --- | --- |
| redact | none | Global replacement |
| remove | none | Delete the entire object property |
| replace | value | Trusted literal using replacement limits |
| mask | keep_start, keep_end | Preserve up to 128 total Unicode scalar values around three stars. Short or nonstring inputs become three stars. Grapheme clusters may split. |
| email | none | Keep the first local character and domain when the local part has at least two characters and the basic shape matches. Otherwise use the global replacement. No email validation is implied. |

## CLI

```text
logveil init [-o FILE]
logveil validate-config [-c FILE]
logveil redact [FILE|-] [-o FILE] [-c FILE] [--format json|ndjson]
               [--profile standard|strict|custom] [--field NAME]... [--stats]
```

Init creates a strict TOML template or strict JSON with a .json extension. Files are opened exclusively for creation. The CLI never appends or overwrites. Profile overrides the configured mode. Fields extend the policy. Existing explicit rules keep their precedence. Without a path or with a dash the CLI reads stdin. A .json input defaults to one document. All other inputs default to NDJSON. Use explicit --format json for pretty-printed stdin. Whitespace-only NDJSON lines are skipped within limits. Empty NDJSON is a valid empty stream. Malformed records stop processing with a physical line number.

| Exit | Meaning |
| --- | --- |
| 0 | Success |
| 2 | Arguments or configuration rejected |
| 3 | Record rejected |
| 4 | Input, creation or output error |

## WebAssembly

After `npm run build:wasm`, import init and Engine from the generated apps/web/src/engine/logveil.js. Await init(), then call `new Engine(JSON.stringify({redaction:{mode:"strict"}}))`. Use `engine.redact(jsonText)`. Read input_bytes, output_bytes, matched, changed and removed immediately after each call. Counters reset on failure. Catch errors without logging input. Call `engine.free()` in a finally block. The interface takes one document at a time. The playground limits preview to 64 KiB and displays elapsed time for the synchronous engine call. Its JSON formatting and diff decoration run locally in JavaScript.

## Limits and failure semantics

1. Only object and array roots are accepted. Array elements that are free strings have no keys. Sensitive data in keys, messages, embedded JSON strings, unknown aliases and unselected environment values can pass through. Never rely on this tool alone for anonymization or regulatory compliance.
2. Input must be UTF-8. Duplicate keys in raw events are rejected. Parsing a document before handing it to LogVeil may already have collapsed duplicates. Number handling follows serde_json with signed or unsigned 64-bit integers and finite binary64 floats. Larger integers and decimal fractions can round. JavaScript object numbers have additional precision limits. Represent exact identifiers as strings.
3. Input size excludes NDJSON line terminators. A per-record tree can occupy substantially more RAM than its serialized form. The parser has an independent recursion guard. Replacement expansion and compact output are capped at the larger of 4 KiB or four times the input limit. A successful expanded result may exceed the input limit on a second pass. Idempotence applies to accepted results under the same policy.
4. Diagnostics omit raw values. Only validated results leave the private buffer. File and pipe failures may leave previous sanitized lines or a partial sanitized write. Check status before consuming a file. Keep all policy values nonsensitive.
5. Browser editing is in memory. No telemetry, application persistence or log uploads. External clipboard managers, downloads, OS paging, browser extensions, upstream middleware and downstream sinks are outside the engine.
