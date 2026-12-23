# Performance and stability protocol

[Phase 3 verification](REPORT.md) · [Historical Phase 2 study](../phase2/performance.md) · [Raw measurements](../../benchmarks/phase3)

All tests used synthetic data. The timing host ran Windows 11 Pro build 26200 on an AMD Ryzen 7 5700X with eight cores, sixteen logical processors and about 47.9 GiB visible RAM. The toolchain included Rust 1.94.1, LLVM 21.1.8, Node 24.19.0, Python 3.14.3, Chrome 159.0.8154.113, Go 1.27.5 and JDK 25.0.2. Container checks ran on Docker 26.1.5 under WSL. Use decimal MB for throughput and binary MiB for memory.

## Reference and controls

The private Phase 2 source snapshot had SHA-256 `1ef5ec08bb79bc3ef73db6e4bd75f66c6075e24769fd1b96d1ba3c6bc0327e24`. That archive remains separate from this candidate. Its four core Rust source files, native Python Rust wrapper, CLI main, probe and flat and nested fixtures matched this tree byte for byte. Version metadata and build outputs may differ. New concurrency is opt-in. There is no basis for attributing the variation in this study to a new synchronous algorithm.

Rebuild the two trees in separate locations. With the baseline extracted into its own trusted directory and the current tree as the working directory, run the following in PowerShell. Use a new output path. Python needs psutil. These commands require the local baseline and do not fetch a LogVeil package.

```powershell
$before = Resolve-Path .local/phase3/baseline
foreach ($label in 'before','after') {
  $source = if ($label -eq 'before') { $before } else { '.' }
  cargo build --locked --release --manifest-path "$source/benchmarks/probe/Cargo.toml" --target-dir "target/phase3-$label"
  cargo build --locked --release --manifest-path "$source/benchmarks/probe/Cargo.toml" --target-dir "target/phase3-$label-alloc" --features allocations
}
cargo build --locked --release -p logveil-cli --manifest-path "$before/Cargo.toml"
cargo build --locked --release -p logveil-cli
python benchmarks/compare.py --phase3 --folder target/paired
python benchmarks/cli_compare.py "$before/target/release/logveil.exe" target/release/logveil.exe | Set-Content -Encoding ascii target/paired/cli.jsonl
```

[The harness](../../benchmarks/compare.py) alternates release executables. Each of nine independent processes per build and shape inherits affinity to logical CPU 4. A compiled standard policy processes 50,000 warm-up events followed by one million owned-result calls per sample. Each record is either [133 bytes flat](../../benchmarks/flat.json) or [291 bytes nested](../../benchmarks/nested.json). A separate pass times 30,000 individual calls. The median of the nine per-process percentiles differs from pooling every sample. The Windows timer quantizes short durations. CPU use is relative to one logical processor. Process RSS measurements are subject to sampling and OS working set management.

The unpinned worker sweep uses three processes per worker count, 10,000 warm-up events and 500,000 measured events. This synthetic multithreaded probe is separate from the asynchronous runtime. [Allocation counts](../../benchmarks/phase3/allocations.csv) use the instrumented probe after 5,000 warm-up events and count 10,000 calls. Flat results used three allocations and 198 requested bytes per record. Nested results used three allocations, one reallocation, 682 requested bytes and 323 reallocation bytes per record. The totals matched across versions. They are allocator traffic, not live heap sizes.

## CLI startup and memory

The original Phase 2 report recorded a startup median change from 6.21 to 6.70 ms, and one million-record peak sample from 5,206,016 to 5,525,504 bytes. Single file samples and unmatched launches cannot isolate a regression. The [new harness](../../benchmarks/cli_compare.py) alternates 31 one-event processes per build, including Python process launch, pipes and exit. It then runs seven file-to-file processes per build, one million 134-byte NDJSON lines each, checks every output byte outside the measured interval and records the Windows process high-water mark. The temporary synthetic input and outputs are removed at the end. CPU is sampled every two milliseconds. Cache state, power management and host scheduling remain uncontrolled.

| Experiment under concurrent load | Median launch | File records/s | Median peak bytes |
| --- | ---: | ---: | ---: |
| [Phase 2](../../benchmarks/phase3/cli.jsonl) | 8.351 ms | 1,095,508 | 5,099,520 |
| rc.2 | 8.238 ms | 1,093,203 | 5,197,824 |
| Experimental smaller buffers | 8.262 ms | 1,060,605 | 5,152,768 |
| [Phase 2 in separate LTO trial](../../benchmarks/phase3/thin.jsonl) | 13.403 ms | 477,232 | 5,591,040 |
| rc.2 in that trial | 13.968 ms | 524,538 | 5,525,504 |
| Experimental thin LTO build | 14.450 ms | 470,715 | 5,492,736 |

Reducing buffers from 64 KiB to 16 KiB saved 45,056 bytes against the paired candidate while reducing median file throughput by about 3%. Thin LTO reduced the Windows executable from 1,358,848 to 1,260,544 bytes. In its own loaded trial the smaller executable had slower startup and file processing than the candidate. Keep the existing defaults. Compare only within a trial. No inference about compiler quality or guaranteed memory cost follows from these noisy runs.

### Windows launch diagnostic

The [repeat](../../benchmarks/phase3/repeat/cli.jsonl) finished at approximately 59 ms per one-event process for both builds. During an additional launch diagnostic, an rc.2 --version child stalled for over a minute with zero observed CPU time and no recorded I/O. The stalled diagnostic was terminated. Its buffered output was empty. The [revised harness](../../benchmarks/startup.py) adds a five-second subprocess timeout and flushes every observation. It alternates two builds, console inheritance versus CREATE_NO_WINDOW, and --version versus one checked event. There is one warm-up round and 31 measured rounds for each combination. The [completed run](../../benchmarks/phase3/repeat/terminal.csv) retained 248 observations.

| Median elapsed time | Phase 2 version | rc.2 version | Phase 2 event | rc.2 event |
| --- | ---: | ---: | ---: | ---: |
| Inherited console | 234.937 ms | 188.854 ms | 185.771 ms | 163.656 ms |
| CREATE_NO_WINDOW | 459.025 ms | 405.331 ms | 415.827 ms | 518.907 ms |

Both executables showed much higher costs even on the version path. Changing console flags affected the distribution. Repeated process launches varied substantially over time. These measurements include Windows process creation and scheduling. The specific cause of the stall remains unresolved. Do not use a per-event process in latency-sensitive integrations. Reproduce with `python benchmarks/startup.py BEFORE_EXE AFTER_EXE NEW_CSV` on a second Windows host before recommending a startup budget.

## Adapter costs

The following results were captured during background work. Repeated synthetic fixtures allow local troubleshooting. Work per row differs substantially.

| Boundary | Observed | Scope |
| --- | ---: | --- |
| [Node raw JSON](../../benchmarks/phase3/bindings.jsonl) | 594,152/s | 100k, median of three, 5k warm-up |
| Node object | 121,611/s | Includes object validation and conversion |
| WASM in Node | 357,787/s | Same flat record |
| [Chrome WASM](../../benchmarks/phase3/browser.jsonl) | 570,451 flat, 194,742 nested/s | Engine calls in a browser page, excludes painting |
| [Python native](../../benchmarks/phase3/integrations.jsonl) | 794,651/s | Strict, verified batches of 128, 12,800 records per run, median of five |
| Python OpenTelemetry | 46,053/s | Projection, in-memory export and result decoding and verification |
| Local Action | 53,211/s | 10k records including Node startup, file I/O and verification |
| [Go](../../benchmarks/phase3/clients.json) | 24,946 ns/op | 10k warm exchanges, 833 B and 12 allocations per op on Go side |
| Java | 50,864 ns/op | 100 warm-up calls, 10k checked exchanges, one trial |
| Docker amd64 | 7,348 and 7,178/s | Two sets of three fresh launches with 10k records each, median per set |
| Docker arm64 | 7,525 and 6,222/s | Same method with explicit QEMU emulation. Startup dominates |

Use `node benchmarks/bindings.mjs --wasm`, `node benchmarks/browser.mjs` and `python benchmarks/integrations.py` after building the SDKs and installing the OTel extra. For the client trials set LOGVEIL_BIN to the absolute CLI path and run `go test -bench BenchmarkPipe -benchtime=10000x -benchmem` inside integrations/go and `mvn -f integrations/java/pom.xml verify` from the repository root. See the [container test procedure](../../integrations/docker/README.md). For the runtime run `cargo run --release --locked -p logveil-runtime --example measure`. It clones and validates 65,536 events per repetition, with five measured repetitions per worker and batch combination. The [slow-reader and reload workload](../../crates/logveil-runtime/examples/churn.rs) is a correctness stress test. Its delays are intentional.

## Continuous workload

Use the matching Python environment for each build and run `python benchmarks/soak.py --seconds 7200 --output PATH` once per build with a fresh output path. An interruption ended the first [partial trials](../../benchmarks/phase3/interrupted) after 5,970 seconds for the reference and 5,180 seconds for the candidate. The first paired benchmarks, adapter tests, browser tests and builds ran during that period. The partial trials are excluded from the stability results. Both full tests restarted together with the same two native module hashes. Their rates reflect simultaneous checked work on a shared host. The subsequent paired repeat waits for both processes to exit.

The [driver](../../benchmarks/soak.py) warms up 1,000 batches, then repeatedly processes 128 UTF-8 records of varying length with Arabic names, nested email fields and tokens. It checks every result against independently constructed compact JSON plus counts of processed, matched, changed and removed fields. Every 1,024 batches within each interval it requires a malformed record to fail safely. A mismatch or unexpected exception stops the run. Only summary statistics and module hashes enter the evidence files.

Ten-second samples record CPU, resident bytes, peak working set, handles, threads, rate, rejection and error counts. Latency samples time every 32nd batch including validation. The summary reports the median interval p50, p95 and p99 for intervals of at least nine seconds. All rates exclude warm-up. The [summary script](../../benchmarks/phase3_report.py) verifies completion, monotonic progress, matching counts and zero unexpected errors. Run it from the root against the archived evidence to recompute the aggregates. Neither a stable process over two hours nor a passing test suite proves the absence of leaks or all possible disclosures.
