# Async Rust and live policies

Use the local `logveil-runtime`, `logveil-core` and `logveil-config` path dependencies with Tokio 1. The synchronous core remains usable on its own. The [live example](../crates/logveil-runtime/examples/live.rs) reads NDJSON from stdin. It polls a trusted TOML file every 500 ms and drains admitted records after Ctrl+C.

```sh
cargo run --locked -p logveil-runtime --example live -- examples/logveil.toml
cargo test --locked -p logveil-runtime
cargo run --locked --release -p logveil-runtime --example measure
cargo run --locked --release -p logveil-runtime --example churn
```

The measure example checks ordered batches at several worker counts. The churn example exercises a shared processor with a deliberately slow pipe, concurrent batches and 10,000 policy rotations. Each round checks invalid and stale updates. It emits only aggregate counts and time.

Use a private copy of the policy for editing. Send an event only after validating its schema. Audit unknown aliases and avoid sensitive fields in names or replacement constants. The watcher cannot tell a valid but incomplete file from an intentional revision. Write the entire policy to a separate, protected file in the same directory, validate it, then replace the watched path atomically. Use a trusted directory and an OS-specific atomic replace operation. Do not use in-place writes.

## Processor

A `Processor` shares one policy, revision counter and fixed worker pool across all clones. `Processor::new` accepts an already compiled `Redactor` and `Options`. A snapshot starts at revision 1. `snapshot()` returns the current revision and an immutable shared engine. A concurrent reader can safely finish on the old revision.

```rust
use logveil_core::Redactor;
use logveil_runtime::{Options, Processor};

async fn process() -> Result<(), logveil_runtime::Error> {
    let processor = Processor::new(Redactor::default(), Options::default())?;
    let (revision, _) = processor.snapshot()?;
    let policy = br#"{"redaction":{"mode":"strict"}}"#;
    processor.update(revision, policy, false)?;
    let (rows, counts) = processor.batch(vec![br#"{"token":"DEMO"}"#.to_vec()]).await?;
    assert_eq!(counts.changed, 1);
    assert_eq!(rows[0], r#"{"token":"[REDACTED]"}"#);
    Ok(())
}
```

`update(revision, bytes, toml)` parses JSON when the flag is false and TOML when true. `replace(revision, config)` compiles outside the write lock. Both validate the new resource limits, compare the expected revision and install the engine in one critical section. Stale writers receive `Superseded`. Read the latest revision and reconcile edits explicitly. Malformed updates, blank TOML reloads and unsupported settings leave the current configuration active. An explicit empty JSON object selects the core defaults.

`watch_file(path, period, stop)` checks a regular file every 20 ms or longer. A .toml suffix selects TOML. Polling uses bounded reads on blocking workers. Applied and rejected counters describe attempts, so an invalid file can cause multiple rejections. The first successful load counts as an application. Use one source of policy updates. The watcher skips unchanged accepted bytes and cannot detect missed intermediate versions.

## Resource limits and cancellation

| Option | Default | Allowed |
| --- | --- | --- |
| workers | 4 | 1–64 across clones |
| max_records | 4,096 | 1–65,536 per explicit batch |
| max_bytes | 16 MiB | 1–268,435,456 per batch input and separately per batch output |

`max_record_size` must fit in `max_bytes / workers`. A batch splits ordered chunks across blocking workers and checks a shared output budget. In-progress records can temporarily use additional space. The byte limits describe payloads. Account separately for parsing metadata, buffered I/O, caller-owned input, task stacks and the number of concurrent requests. Use bounded queues before calling the processor. Each new processor starts exactly `workers` dedicated threads. Cloning shares them. Reuse one processor per policy, since separate processors have separate limits. An asynchronous permit covers the queue and execution, including file reads. The queue capacity is `workers` and at most that many jobs are queued or running in total. Waiting callers retain their inputs. No host blocking-pool setting is required. Thread creation failure returns `Error::Worker`. Dropping the last clone closes admission. Workers finish accepted work and exit without synchronously joining on an async executor. Await all active calls before exiting the host.

`batch` takes ownership of a vector of byte vectors and returns ordered compact JSON strings and aggregate counts. One revision applies to the entire batch. Failure returns no batch. Work already executing on a blocking thread may finish in the background.

`stream(reader, writer, stop)` accepts Tokio AsyncBufRead and AsyncWrite. It captures the active revision at each completed frame, skips blank lines and admits up to the worker count per stream. Output order follows input order. Each line is flushed to support interactive pipes. Backpressure pauses new reads. The result includes totals, last emitted revision and a stop indicator. Input statistics exclude framing and output statistics exclude added newlines.

Send true over the watch channel or close the sender. The processor drains admitted work and flushes. A partial line is discarded on shutdown. Ordinary EOF processes a final unterminated record. The caller must keep the sink responsive while draining. An I/O or record error stops the stream. Prior safe output may remain, including a partial write. Do not retry by forwarding the raw source. Keep secrets out of application errors, metrics and tracing spans.
