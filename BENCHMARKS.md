# Performance measurements

## 0.1.0-rc.4

The [controlled rebuild investigation](docs/phase6/PERFORMANCE.md) reproduces the earlier slowdown with retained executables and tests whether it survives a clean rebuild. The browser charts use the twelve-process medians from the Rust 1.100.1 comparison.

The [default consumer review](docs/phase5/REVIEW.md) compares thread growth under simultaneous ordered batches and streaming. The supervisor stopped RC3 at 136 process threads. The revised processor ran for 600 seconds and peaked at 24 process threads. This is a resource-bound test. For paired CLI, core, asynchronous, Node, Python and WebAssembly results see [the RC4 measurements](docs/phase5/PERFORMANCE.md).

## Local 0.1.0-rc.3

The [RC3 performance review](docs/phase4/PERFORMANCE.md) covers startup, the historical p99 replay, two RC2 versus RC3 comparisons, allocation counters, binding measurements and sustained runtime tests. The [raw measurements](benchmarks/phase4) include all samples. The sections below describe earlier candidates.

## Local 0.1.0-rc.2

See the [Phase 3 verification report](docs/phase3/REPORT.md) for paired measurements, the two-hour stability checks, startup and working set experiments, integration costs and uncertainties. The [current data](benchmarks/phase3) includes runs made under concurrent load. Independent launch tests include operating system process creation. In-memory core rates exclude file I/O and application costs.

The [Phase 2 comparison](docs/phase2/performance.md) uses alternating processes and reports variability, allocations, latency, memory, CPU, Python and scaling. Data below describes the archived rc.1.

## Original rc.1 measurements

Local observations on 2026-12-23. These are synthetic single-machine runs. They do not predict other applications or compare LogVeil with other products.

## Environment

Windows 11 Pro 10.0.26200, AMD Ryzen 7 5700X, 8 cores / 16 logical processors, about 47.9 GiB visible memory. Rust and Cargo 1.94.1, x86_64-pc-windows-msvc, LLVM 21.1.8, optimized builds. Node 24.19.0, Python 3.14.3 with psutil 7.2.2, Chrome 159.0.8154.113, wasm-bindgen 0.2.130. No CPU pinning or frequency control. Other workloads and cache state can affect results.

## Rust core

[Harness](crates/logveil-core/benches/records.rs) uses cargo bench, Instant and black_box. A reusable standard policy processes the same [133-byte flat](benchmarks/flat.json) or [291-byte nested](benchmarks/nested.json) UTF-8 record in memory. Each operation parses, matches, redacts, serializes and drops its output. Warm up 5,000 times per shape. Take the median elapsed time of three batches at each size. Report arithmetic mean cost from that selected batch. Time up to 100,000 separate calls with per-operation timer overhead and nearest-rank percentiles. Decimal MB/s uses input bytes. Windows timer granularity is visible. The short batches are noisy.

| Shape | Count | Records/s | MB/s | Mean µs | P50 µs | P95 µs | P99 µs |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Flat | 1,000 | 542,977 | 72.22 | 1.842 | 1.9 | 1.9 | 2.0 |
| Flat | 10,000 | 538,349 | 71.60 | 1.858 | 1.9 | 2.4 | 4.1 |
| Flat | 100,000 | 527,619 | 70.17 | 1.895 | 1.9 | 2.3 | 2.4 |
| Flat | 1,000,000 | 518,875 | 69.01 | 1.927 | 1.9 | 3.4 | 3.9 |
| Nested | 1,000 | 189,912 | 55.26 | 5.266 | 5.3 | 5.4 | 5.5 |
| Nested | 10,000 | 179,383 | 52.20 | 5.575 | 5.3 | 6.6 | 6.9 |
| Nested | 100,000 | 180,560 | 52.54 | 5.538 | 5.7 | 10.9 | 11.9 |
| Nested | 1,000,000 | 177,101 | 51.54 | 5.646 | 5.3 | 6.6 | 9.1 |

## Measured optimization

Initially every key incurred allocation and Unicode normalization. A fast path now borrows lowercase ASCII keys without separators. Other names take the original normalization path. Compare [before](benchmarks/before.csv) and [after](benchmarks/after.csv).

| One million events | Before records/s | After records/s | Throughput change |
| --- | ---: | ---: | ---: |
| Flat | 321,871 | 518,875 | +61.2% |
| Nested | 152,947 | 177,101 | +15.8% |

The 100k nested P95 and P99 worsened in this run. Changes to throughput should be assessed independently from tail latency. The original measurements precede later configuration validation changes outside the timed loop. To reproduce the baseline in a disposable copy of the same tree, replace the borrowed key branch in Redactor::walk with `let owned = normalize(key); let name = owned.as_str();` and repeat the same harness.

## CLI process

[Raw process samples](benchmarks/process.jsonl) use one file-to-file run per size. Each record adds one LF byte. File preparation and output verification are excluded. Startup, disk I/O, buffered writes and process exit are included. A separate 21-run median for process launch through one record on stdin and exit was **7.715 ms** with stdout discarded. This is end-to-end startup, including Python's launch overhead.

| Count | Seconds | Records/s | Input MB/s | Peak working set | CPU time |
| ---: | ---: | ---: | ---: | ---: | ---: |
| 1,000 | 0.01171 | 85,395 | 11.44 | 5.32 MiB | below useful resolution |
| 10,000 | 0.03022 | 330,909 | 44.34 | 4.94 MiB | below useful resolution |
| 100,000 | 0.22182 | 450,811 | 60.41 | 4.93 MiB | 0.219 s |
| 1,000,000 | 2.13513 | 468,355 | 62.76 | 5.41 MiB | 2.125 s |

The 134 MB file used about 99.5% of one core. psutil polled every 2 ms and recorded peak_wset plus the last available user and system CPU values. CPU tick granularity can give ratios over 100% on the two shortest runs. Ignore those ratios. The small working-set spread supports bounded streaming for fixed record size. It does not bound a worst-case single tree. Array and object allocation overhead depends on shape.

## Host bindings

[Node results](benchmarks/bindings.jsonl) and [browser results](benchmarks/browser.jsonl) use a compiled policy, 5,000 warmups and the median of three 100,000-call batches. Browser timings cover the compiled WebAssembly call with JS glue. Rendering, formatting, initial module load and startup are excluded.

| Host | Shape | Records/s | Mean µs |
| --- | --- | ---: | ---: |
| Node native JSON | Flat | 375,071 | 2.666 |
| Node object | Flat | 213,954 | 4.674 |
| WebAssembly in Node | Flat | 383,455 | 2.608 |
| WebAssembly in headless Chrome | Flat | 385,208 | 2.596 |
| WebAssembly in headless Chrome | Nested | 169,924 | 5.885 |

The Node JSON path was 0.771 µs above the 100k Rust flat mean. The object path added 2.008 µs over Node JSON, including snapshot checks and JSON conversion. These are differences between separate runs and include runtime and measurement noise. They do not isolate pure FFI cost.

## Final verification run

After the configuration validation changes, a [separate core run](benchmarks/verification.csv) measured 409,320 flat and 177,900 nested records/s at one million events. The flat result was 21% below the first optimized run and 27.2% above the initial baseline. The cause of the variation has not been isolated. Both sets are retained to avoid selecting only the fastest observation. Do not treat either as a guaranteed rate.

The [repeat host and process run](benchmarks/verification.jsonl) measured 482,567 records/s for the CLI (2.072 s, 4.96 MiB peak, 99.5% of one core). Launch through one record took a median 6.21 ms. Native Node measured 379,236 records/s for JSON and 215,157 for objects. Chrome measured 423,729 flat and 170,882 nested records/s in WebAssembly.

## Reproduce

Build the workspace as described in the [README](README.md#build-the-workspace). Use a local Python virtual environment for psutil.

```sh
cargo bench -p logveil-core --bench records
cargo build --locked --release -p logveil-cli
python -m pip install psutil==7.2.2
python benchmarks/process.py
node benchmarks/bindings.mjs --wasm
node benchmarks/browser.mjs
```

The browser harness starts and closes a loopback Vite server. Allow at least 350 MB for temporary dataset and output files in addition to build artifacts. The process harness uses a temporary directory and checks the sanitized output count.
