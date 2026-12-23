# Architecture

An immutable Rust policy processes one complete event at a time. All adapters share the same matching semantics.

```text
TOML / JSON files -> config -> core <- native Node class <- typed JS facade
                              ^  ^
CLI BufRead -> record --------+  +--- wasm-bindgen <- local browser
                 |
            sanitized JSON -> Write
```

## Decisions

1. Bound work at the record boundary. For a JSON file the whole document is one record. For NDJSON the CLI reads through a capped buffer, processes one line, then writes before advancing. Blocking I/O naturally limits read-ahead. No worker queue, retry spool, remote lookup or telemetry.
2. Validate settings before accepting input. Field matching is independent of the host. Match object properties at every depth and allow root-relative selectors with explicit array steps. Parent decisions cover entire subtrees. Masking intentionally reveals selected characters. Strict is the safest built-in choice.
3. Transcode private UTF-8 bytes into a buffer. Complete syntax, duplicate, depth and size checks before releasing the result. Never write a raw fallback or attach payloads to errors. An I/O failure may truncate a sanitized write. Earlier successful records can remain visible. No all-file transaction.
4. Keep CLI and binding dependencies outside core. An N-API addon and a PyO3 extension call compiled Rust policies in process. A local WebAssembly build avoids a service and shares Rust logic. Reject errors at each boundary with static messages.
5. Prefer one Vite application with distinct documentation and playground routes. Synthetic examples are shipped with the app. User data stays in volatile component state.

## Data paths

A serde visitor processes raw JSON once. Unescaped keys borrow the input. A small inline set detects duplicate properties before moving to randomized hashing for wider maps. Escaped keys survive parser scratch-buffer reuse. A field lookup borrows canonical names or reuses normalization storage. Ordered path rules are grouped by final field. Path tracking is skipped when no path rules exist. Hidden subtrees still undergo validation. A second API for borrowed serde_json values clones its input after size and depth checks. Property tests compare both implementations.

The CLI calls the same bounded NDJSON pipeline as Rust users. It reuses two buffers and blocks on writes. Python releases the GIL during Rust processing and handles binary lines and short writes in its wrapper. Node checks for unsupported object shapes, offers a raw JSON path and exposes an async iterator with synchronous work per item. Batches return only after every result is valid. The SDKs check limits before passing lists to Rust. Materializing an object in the caller can already consume substantial memory. Prefer bytes from a capped reader for untrusted traffic.

## Optional runtime

The [Tokio processor](docs/runtime.md) sits above the synchronous core. Readers clone the immutable redactor and revision under a short read lock. The updater compiles and validates a complete replacement first. The write lock covers revision comparison and the swap. File watching uses the same path as programmatic updates. Readers already in progress may finish on an older snapshot.

Explicit batches share one snapshot and one output byte budget. Ordered chunks run on blocking workers. Processor clones share a semaphore. Async NDJSON streams admit at most one worker window of complete records per stream. They poll the oldest result alongside input, so a short interactive request can get a response before EOF. A slow sink limits subsequent admission. Shutdown drains accepted work and discards a partially read frame. The caller must also bound simultaneous streams and set appropriate I/O deadlines.

## Host interfaces

- Go and Java serialize compact JSON exchanges over one long-lived, trusted CLI per client. A timeout or framing failure retires the process. A Spring Boot configuration owns the Java client's lifecycle. Both sides need a compatible CLI version and policy.
- The optional OpenTelemetry Python adapter projects structured bodies and attributes through the Python binding. It intentionally drops original resources, scope, exception metadata and correlation identifiers. A user-selected downstream sink is the only export path.
- Docker images package the static CLI, policies and notices. The local composite Action, VS Code extension and browser application bundle identical WebAssembly bytes. Editor comparisons expose an explicit in-memory original view. Export and Action destinations require new files.
- [Release checks](docs/release.md) compare archive contents across these distribution paths. Every language uses a Rust engine. The adapters differ in their supported representations, framing and lifecycle.

## Trust boundary

Rules and replacement strings are trusted policy. Unknown names, sensitive keys themselves, data inside strings, application exception metadata and upstream loggers all fall outside field matching. Never pass arbitrary error objects or request instances. Select a small structured event first. No secure memory erasure is promised. Process dumps, extensions, clipboard history, downloaded files and downstream storage require separate controls.
