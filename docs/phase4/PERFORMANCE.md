# RC3 measurements and startup investigation

These are local results on a shared Windows 11 Pro x64 host with an AMD Ryzen 7 5700X, 8 cores and 16 logical CPUs. Tools included Rust 1.94.1, Node 24.19.0, CPython 3.14.3, Go 1.27.5 and JDK 25.0.2. Use the raw files for distributions. No result is a service-level guarantee.

## Windows startup remains open

The previously reported stalled RC2 `--version` invocation has no thread trace or timestamp at entry to main. Its specific cause is unresolved. A process can exist before initialization completes, as described in the [Windows process creation reference](https://learn.microsoft.com/en-us/windows/win32/api/processthreadsapi/nf-processthreadsapi-createprocessw). A stalled OS call is outside the reach of application timeouts in that process.

We ran [launch_control.py](../../benchmarks/launch_control.py) in fresh, disposable source trees with the original executable, a clean build, a separate build instrumented around main and a minimal Rust control. Each has 15 rotating trials in both normal and CREATE_NO_WINDOW modes. The six-second communication timeout begins after the synchronous launch returns. External elapsed times use a monotonic counter. Child entry and return marks use cross-process wall time. Each column is a separate median in ms. Instrumentation can itself change timing.

| Build | Default total | No-window total | Default to main | Default in main |
| --- | ---: | ---: | ---: | ---: |
| [RC2 original](../../benchmarks/phase4/rc2-startup.csv) | 93.407 | 184.903 | — | — |
| RC2 clean | 88.267 | 208.771 | — | — |
| RC2 instrumented | 114.781 | 180.586 | 77.710 | 0.143 |
| RC2 control | 83.049 | 184.158 | 67.111 | 0.000 |
| [RC3 packaged build](../../benchmarks/phase4/rc3-startup.csv) | 194.451 | 632.291 | — | — |
| RC3 clean | 237.517 | 315.384 | — | — |
| RC3 instrumented | 221.474 | 307.754 | 139.343 | 0.189 |
| RC3 control | 174.351 | 400.665 | 104.751 | 0.000 |

All 240 calls returned correct versions with no timeouts. The slowest was 1.844 s. The two control series ran at different times and host loads. The larger RC3 times warrant investigation. The control also slowed substantially. In these traces most variability was outside application logic. A separate [Go assembler launch](startup-control.json) remained at zero CPU with one thread in Initialized for 238 seconds. A command interpreter launching an isolated sample also stalled at zero CPU for 177 seconds. We retired the affected test processes and repeated their jobs successfully. This evidence makes host or process-launch delays plausible. It cannot discriminate scheduling, process inspection, runtime initialization or a problem specific to the original invocation.

[WSL x64](../../benchmarks/phase4/linux-startup-ns.json) ran 31 alternating launches of each RC3 binary. Median duration was 1.654 ms for a native GNU build on the Linux filesystem and 11.575 ms for the released musl executable on the Windows mount. Filesystem and linkage differ. Do not infer an OS speed ratio.

Keep the issue open. For a recurrence collect process creation, first-thread scheduling, entry and termination timestamps on a dedicated Windows host with a synthetic fixture. Record the parent, console mode and filesystem. Avoid event data and environment dumps. Test on a second Windows installation before claiming a cause. A timeout does not make replay safe.

## Per-record throughput and tails

The [probe](../../benchmarks/probe) uses 133-byte flat and 291-byte nested synthetic JSON. Build release probes for the archived RC2 and current sources with `cargo build --locked --release --manifest-path benchmarks/probe/Cargo.toml --target-dir ABSOLUTE_OUTPUT` in each checkout. Use `target/phase4-before` and `target/phase4-after` under the comparison checkout. Repeat with `--features allocations` in directories with the suffix `-alloc`. Run `python benchmarks/compare.py --phase4 --runs 9 --folder benchmarks/phase4/new-run` with psutil. The primary rows have pinned=1. The secondary thread sweeps have separate workload sizes.

Nine alternating pairs per shape, one pinned logical processor, 50,000 warm-ups, one million operations and a separate latency sample of 30,000 calls per process. The table reports medians of run-level statistics. CV is sample standard deviation over mean throughput. No outliers removed. The first series overlapped browser and installation work. The repeat ran after sustained work with other activity still possible on this machine.

| Run | Shape | Records/s | MB/s | CV | Mean ns | p50 / p95 / p99 ns |
| --- | --- | ---: | ---: | ---: | ---: | ---: |
| [First](../../benchmarks/phase4/paired/throughput.csv) RC2 | Flat | 1,140,888 | 151.7 | 24.0% | 876.5 | 800 / 800 / 1,500 |
| First RC3 | Flat | 1,315,576 | 175.0 | 29.2% | 760.1 | 800 / 1,100 / 1,500 |
| First RC2 | Nested | 472,206 | 137.4 | 14.4% | 2,117.7 | 1,800 / 3,200 / 3,900 |
| First RC3 | Nested | 512,882 | 149.2 | 13.3% | 1,949.8 | 1,800 / 3,200 / 3,600 |
| [Repeat](../../benchmarks/phase4/repeat/throughput.csv) RC2 | Flat | 1,224,697 | 162.9 | 26.2% | 816.5 | 800 / 1,300 / 1,600 |
| Repeat RC3 | Flat | 1,270,724 | 169.0 | 16.4% | 787.0 | 800 / 800 / 1,400 |
| Repeat RC2 | Nested | 491,593 | 143.1 | 27.1% | 2,034.2 | 1,800 / 2,600 / 3,500 |
| Repeat RC3 | Nested | 543,585 | 158.2 | 10.7% | 1,839.6 | 1,800 / 1,900 / 3,600 |

**Nested tail finding.** The [original repeat](../../benchmarks/phase3/repeat/throughput.csv) compared Phase 2 with RC2. Replaying [those two probes](../../benchmarks/phase4/phase3-probes.txt) with the same script and `--phase3` under concurrent load yielded [4,300 ns for both](../../benchmarks/phase4/historical/throughput.csv), versus 2,400 and 2,900 ns originally. A [second complete replay](../../benchmarks/phase4/historical-repeat/throughput.csv) yielded 3,900 and 3,800 ns respectively. One intervening attempt failed before producing a completed group. The benchmark process exceeded the 60-second execution deadline and the supervisor timed out waiting ten more seconds after requesting termination. No surviving probe was observed when work resumed. That attempt had no usable timing distribution. The 500 ns separation did not reproduce. RC3 minus RC2 changed from −300 to +100 ns across two further comparisons. One RC2 repeat reached 18,600 ns. Scheduling, 100 ns clock granularity and run-to-run variability limit interpretation. No tail-latency fix or sustained speedup is established.

[Allocation counters](../../benchmarks/phase4/repeat/allocations.csv) were identical between releases. Over 10,000 records both allocated 30,000 times, with 1,980,000 bytes flat or 6,820,000 bytes nested. Nested incurred 10,000 reallocations totaling 3,230,000 bytes. Allocated bytes differ from peak resident memory.

## File, runtime and bindings

[CLI data](../../benchmarks/phase4/cli.jsonl) comes from `python benchmarks/cli_compare.py --phase4 RC2_BINARY RC3_BINARY`. One pinned processor, 31 alternating one-record launches and seven alternating one-million-record NDJSON files. The timer includes process and file I/O. Every result was checked afterward. Peak working set and CPU are sampled at roughly 2 ms intervals.

| Metric | RC2 | RC3 |
| --- | ---: | ---: |
| Median records/s | 1,053,404 | 1,065,840 |
| Median peak bytes | 5,087,232 | 5,099,520 |
| Median CPU | 89.5% | 89.9% |
| Median one-record launch | 69.203 ms | 66.569 ms |
| Maximum one-record launch | 367.383 ms | 218.830 ms |

The 12 KiB peak increase and 1.2% throughput difference are small relative to host variation. No new buffer tuning was justified.

- [Async runtime](../../benchmarks/phase4/async.txt) medians over five 65,536-record runs at batch size 128 were 891,834 records/s with one worker and 2,214,091 with four. At batch size 2,048, eight workers reached 3,303,276. Run `cargo run --release --locked -p logveil-runtime --example measure`.
- [Node](../../benchmarks/phase4/bindings.jsonl) measured 677,664 raw and 289,603 object calls/s. WASM in Node measured 595,566/s. [Browser](../../benchmarks/phase4/browser.txt) measured 642,674 flat and 282,965 nested/s. Use `node benchmarks/bindings.mjs --wasm` and `node benchmarks/browser.mjs`.
- [Python, OTel and the Action](../../benchmarks/phase4/integrations.jsonl) measured 927,194, 83,703 and 47,621 records/s respectively including validation. Five runs per workload, 12,800 events in Python or a 10,000-row file per Action launch. Use `python benchmarks/integrations.py` with the native wheel installed and LOGVEIL_BIN set.
- [Go](../../benchmarks/phase4/go-final.txt) took a median 36,137 ns per checked pipe exchange across five 10,000-operation runs. The [earlier run](../../benchmarks/phase4/go.txt) took 20,160 ns. The final run overlapped sustained workloads. Java processed 10,000 checked calls in 689,219,500 ns in one JUnit run with JaCoCo. These are different harnesses.

## Sustained verification

The Rust run combines concurrent 128-event batch and stream work with valid and invalid policy changes. The Go and Java loops each send 128 separate requests per timed group. Every output is checked. CSV rows report approximately ten-second windows, cumulative records, process-tree CPU seconds, sampled RSS and handles. The supervisor may miss resource values at exit. Percentiles describe timed groups. They cannot be compared directly to the single-record probe.

| [30-minute runs](../../benchmarks/phase4/sustained) | Checked | Peak sampled RSS | Threads at last sample | Median window p99 |
| --- | ---: | ---: | ---: | ---: |
| Tokio | 988,737,792 | 5.77 MiB | 11 | 1.195 ms |
| Go with CLI | 27,470,848 | 18.02 MiB | 14 | 36.209 ms |
| Java with CLI | 28,695,680 | 68.52 MiB | 21 | 11.880 ms |

All ended normally, with no mismatches or retained CLI workers. The runtime made 60,348 successful rotations, retained 60 handles, and used about 3.2 CPU cores. Go used about 0.57 cores and Java about 0.89. The worst Go window p99 reached 1.313 seconds under contention. This environment cannot establish a latency SLO or prove absence of slower leaks.

The [uncapped trial](../../benchmarks/phase4/uncapped-partial.csv) grew to 387 threads at 310 s and was stopped. The examples now cap Tokio's blocking pool at eight. This is a host runtime setting. Production applications must size their shared pool. The capped run peaked at 14 total threads. [The supervisor and clients](../../benchmarks/clients) and [Rust workload](../../crates/logveil-runtime/examples/sustain.rs) are included.

The 30-minute runs preceded compiler path remapping and final command-argument validation. [Remapped](../../benchmarks/phase4/remapped) and [final](../../benchmarks/phase4/final) five-minute repeats track the exact Windows CLI separately. Retain these distinctions. The earlier two-hour Python evidence belongs to RC2.
