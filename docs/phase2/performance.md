# Phase 2 performance study

23 December 2026 · local synthetic fixtures · Windows 11 Pro build 26200, Ryzen 7 5700X (8 cores, 16 threads), 47.9 GiB visible, x86_64-pc-windows-msvc, Rust and Cargo 1.94.1, LLVM 21.1.8. Node 24.19.0, CPython 3.14.3, psutil 7.2.2, Chrome 159.0.8154.113. Decimal MB, binary MiB. These results describe the test host and specific records. No competitor or production workload was measured.

## Interpreting the old discrepancy

The archived [first](../../benchmarks/after.csv) and [repeat](../../benchmarks/verification.csv) measurements differ by 109,555 flat records/s, a 21.11% decrease relative to 518,875. The nested rates differ by only 0.45%. Each run took the median of three consecutive loops inside one unpinned process with a 5,000-record warm-up per shape. Size sweeps and latency sampling ran in the same process. CPU placement, clock, interfering load, allocator state and the individual replicate times were not recorded. The evidence cannot identify a single historical cause.

Rebuilding the unmodified **original benchmark and rc.1 sources** and launching that same release executable three more times gave [404,467](../../benchmarks/phase2/original-1.csv), [504,208](../../benchmarks/phase2/original-2.csv) and [426,149](../../benchmarks/phase2/original-3.csv) flat events/s at one million. Nested rates were 182,965, 186,758 and 164,961/s. This reproduces much of the variability in the same code. A [current unpinned sweep](../../benchmarks/phase2/current-sweep.csv) using that original harness at 1k / 10k / 100k / 1M finished at 1,223,332 flat and 499,972 nested events/s for 1M. This is separate from the paired experiment.

The [diagnostic experiment](../../benchmarks/phase2/diagnostic.csv) rebuilt rc.1 with a standalone harness. Each row below aggregates seven fresh processes at 200,000 flat records. The harness also checks one record before warm-up. A zero setting skips extra warm-up.

| Affinity | Extra warm-up | Median/s | Min–max/s | CV |
| --- | ---: | ---: | ---: | ---: |
| Free | 0 | 474,681 | 465,382–480,010 | 1.13% |
| Free | 5,000 | 466,253 | 461,727–480,999 | 1.71% |
| CPU 4 | 5,000 | 486,668 | 474,370–488,606 | 1.11% |
| CPU 4 | 100,000 | 484,934 | 474,212–487,750 | 1.05% |

At 5,000 warm-ups, pinning coincided with a 4.38% higher median. Increasing warm-up twentyfold under affinity made little difference. Neither observation explains the full historical gap. A separate free-scheduling sweep of three 500,000-record runs reached 412,881/s at the low end for rc.1 and 12.54% CV on the new single-worker code. Longer runs, an explicit CPU set and alternating processes reduce ambiguity. The experiment does not control frequency, background services or temperature.

## Paired rebuild

The [probe](../../benchmarks/probe/src/main.rs) compiles against the private source snapshot and current tree with the same fixture bytes, standard compiled policy, release settings and black-box consumption. Each version runs in a new process nine times per shape, alternating which version starts each pair. The parent sets logical CPU 4 before spawn. A separate child affinity check confirmed inheritance. Warm-up is 50,000 calls, then 1,000,000 timed calls. Each call accepts bytes and returns an owned compact result. I/O, configuration compilation and the separate latency pass are outside this interval. Expect lower rates on varied, wide or heavily escaped inputs.

| Shape, version | Median records/s | Range | MB/s | Sample variance (records/s)² | CV | CPU | Peak working set B |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| Flat 133 B, rc.1 | 485,143 | 479,669–488,332 | 64.524 | 9,655,473 | 0.64% | 98.9% | 5,246,976 |
| Flat, current | 1,347,299 | 1,342,599–1,362,956 | 179.191 | 46,200,261 | 0.50% | 98.0% | 5,148,672 |
| Nested 291 B, rc.1 | 180,719 | 173,597–184,199 | 52.589 | 8,620,957 | 1.63% | 99.0% | 5,517,312 |
| Nested, current | 542,078 | 526,185–546,407 | 157.745 | 37,203,832 | 1.13% | 99.4% | 5,644,288 |

Throughput rose **2.78× flat** and **3.00× nested**. CV is sample standard deviation divided by the arithmetic mean. CPU time is process CPU divided by elapsed wall time. Memory uses the Windows peak working-set counter polled every 5 ms across process lifetime, including the latency pass. Values are medians. Working sets include code, allocator retention and runtime state. The nested working set went up.

| Shape | Mean ns | p50 ns | p95 ns | p99 ns |
| --- | ---: | ---: | ---: | ---: |
| Flat rc.1 | 2,061.2 | 2,000 | 2,200 | 2,300 |
| Flat current | 742.2 | 800 | 800 | 800 |
| Nested rc.1 | 5,533.4 | 5,400 | 5,700 | 8,000 |
| Nested current | 1,844.8 | 1,800 | 1,900 | 1,900 |

Mean is timed loop duration divided by calls. Percentiles use nearest ranks from 30,000 individually timed serial calls after each throughput run, then medians of process percentiles. Timer overhead and observed 100 ns granularity make equal percentiles unsurprising. No claim about worst-case latency follows from this table. [Process rows](../../benchmarks/phase2/throughput.csv) · [Computed summaries](../../benchmarks/phase2/summary.csv)

## Allocation changes and trade-offs

A separate instrumented binary uses stats_alloc over the system allocator, counting 10,000 calls after 5,000 warm-up operations. Values below are per record. Allocation bytes include growth. Reallocation deltas are shown separately in the [raw file](../../benchmarks/phase2/allocations.csv).

| Case | Allocations | Reallocations | Bytes allocated |
| --- | ---: | ---: | ---: |
| Flat | 18 → 3 | 5 → 0 | 1,281 → 198 |
| Nested | 59 → 3 | 7 → 1 | 5,461 → 682 |

The old path built an owned JSON tree and serialized it. The new one validates and writes into a private buffer in the same visit. Borrowed keys, stack storage for up to eight map keys, reused normalization storage, grouped path lookups and no path stack when unnecessary reduce work. Wide maps still use randomized hashing. The stream reuses input and output storage. Escaped strings, masked values, cross-runtime conversions and output ownership still cost allocations. The measurements compare the complete change set. They cannot assign a separate speedup to each optimization.

## Threads

Three processes per cell, 500,000 total flat events each, no affinity, 10,000 serial warm-up calls. Threads share one immutable policy with independent buffers and include thread creation time. The harness latency column for this sweep is a separate serial measurement. Wall time divided by aggregate events is not request latency under parallel load.

| Workers | rc.1/s | Current/s | Current CPU | Current CV |
| ---: | ---: | ---: | ---: | ---: |
| 1 | 422,477 | 1,148,180 | 100.2% | 12.54% |
| 2 | 794,265 | 2,500,668 | 192.3% | 2.40% |
| 4 | 1,805,795 | 4,491,411 | 375.2% | 5.25% |
| 8 | 2,350,927 | 6,316,776 | 730.9% | 9.25% |
| 16 | 3,323,653 | 6,437,218 | 990.4% | 6.64% |

Beyond eight workers, extra CPU delivered little additional median throughput here. The CLI keeps deterministic ordered writes and bounded read-ahead. Parallelize independent inputs at the caller.

## File and binding observations

These are supplementary [archived](../../benchmarks/verification.jsonl) and [current CLI](../../benchmarks/phase2/process.jsonl) runs. They lack the paired design above. One file-to-file pass per size includes launch and file-system behavior. Startup is the median of 21 one-record subprocesses and rose from 6.21 to 6.70 ms. Process CPU counters are too coarse for short files.

| Lines | rc.1/s | Current/s | Current seconds | Peak B before → after |
| ---: | ---: | ---: | ---: | ---: |
| 1,000 | 87,695 | 104,735 | 0.00955 | 5,234,688 → 5,140,480 |
| 10,000 | 309,029 | 585,768 | 0.01707 | 5,586,944 → 5,148,672 |
| 100,000 | 445,663 | 1,088,921 | 0.09183 | 5,578,752 → 5,128,192 |
| 1,000,000 | 482,567 | 1,164,934 | 0.85842 | 5,206,016 → 5,525,504 |

The 134 MB run fell from 2.07225 s to 0.85842 s at 98.3% CPU, with a 319,488-byte higher peak. A sample of four sizes is evidence for roughly constant space on repeated records. Worst-case memory also depends on width, record size, expansion, and concurrent callers.

| 100k calls per timed loop | rc.1/s | Current/s |
| --- | ---: | ---: |
| Node raw JSON | 379,236 | 734,353 |
| Node plain objects | 215,157 | 290,609 |
| Wasm in Node | 387,081 | 495,590 |
| Chrome Wasm flat | 423,729 | 683,060 |
| Chrome Wasm nested | 170,882 | 317,360 |

[Bindings](../../benchmarks/phase2/bindings.jsonl) · [Browser](../../benchmarks/phase2/browser.jsonl). Node raw and object calls took 1,362 and 3,441 ns on average. Snapshotting and JavaScript JSON conversions cost more than the raw path. Native batch creation adds validation and aggregate counts. In the [batch trial](../../benchmarks/phase2/batch.jsonl) five timed loops of 128,000 records per width followed at least 5,000 warm-up records. At width 1, map won 739,012 vs 351,420/s. At widths 16 and 128 batch reached 798,124 and 831,024/s against map at 722,035 and 646,250/s. Use single calls for single records. Separate hosts, runtimes and clocks prevent inferring an exact FFI-only penalty.

## Native Python comparison

Same strict profile, same synthetic dict, object in and new object out, asserted equal before measurement. The old module calls the archived Windows binary through stdin. The new wheel reuses the compiled engine. Five rounds of 500 calls per case after ten warm-up calls, plus 500 separate latency samples. The old executable path is resolved before timing. These are within-process rounds except that the legacy adapter launches a fresh process per event. Most of the difference comes from removing repeated process creation. [Results](../../benchmarks/phase2/python.jsonl) · [First pass with path resolution inside the loop](../../benchmarks/phase2/python-first.jsonl) · [Repeat after resolving the path in advance](../../benchmarks/phase2/python-repeat.jsonl). The table uses the final wheel after a Python exception-handling cleanup. The earlier two runs reached 176,261 and 180,989 flat objects/s, against 151 and 155/s for rc.1. The final run is slower on flat events.

| Shape | rc.1/s | Current/s | p50 / p95 / p99 µs before | p50 / p95 / p99 µs after |
| --- | ---: | ---: | --- | --- |
| Flat | 140 | 165,514 | 6,483 / 7,875.4 / 10,130.7 | 5.9 / 9.9 / 12.3 |
| Nested | 145 | 89,933 | 6,630.7 / 8,744.9 / 9,777.8 | 10.4 / 16.4 / 21.7 |

Longer native-only rounds of 50,000 calls produced 166,432 and 90,477 objects/s. Raw JSON produced 869,700 and 454,866/s. Batches of 128 over 500 calls reached 946,572 and 486,173/s. On the previous run, nested batches reached 384,422/s against 441,043/s for raw JSON. Measure the preferred width on the target application.

A separate [180-second soak](../../benchmarks/phase2/stability-first.jsonl) checked every output and changed count for **124,685,440** synthetic events, including Arabic text and nested email fields. One engine, 128 different rows repeated, 1,000 batch warm-up, 181 malformed-record probes and one resident-memory sample per second. RSS started at 25,264,128 B, ranged from 25,219,072 to 25,305,088 B and ended at 25,219,072 B. This includes Python and psutil. Sampling can miss transient peaks. The soak ran alongside other development work and was used for correctness and stability only.

The [final wheel soak](../../benchmarks/phase2/stability.jsonl) repeated that protocol for 240 seconds after the exception-handling cleanup. It verified every output for 178,161,920 events plus 241 malformed-input probes. RSS started at 25,231,360 bytes, remained between 25,210,880 and 25,292,800 bytes, and ended at 25,210,880 bytes. The 81,920-byte span is small on this workload. This is a minutes-long stress check, not a multi-day leak test.

## Reproduction

Use the root working directory, Rust release toolchain, both local SDKs and Wasm, local Chrome and `python -m pip install psutil`. Preserve the supplied CSV and JSONL before rerunning. compare, stability and summarize write to benchmarks/phase2. The pinned original source archive is a local artifact and is deliberately absent from version control. The [builder](../../benchmarks/prepare.py) verifies its SHA-256, copies only the same probe with the old lock and builds both variants. It accepts an alternate location via --baseline. Without the matching archive the historical pair cannot be reproduced.

```sh
python benchmarks/prepare.py
python benchmarks/compare.py --diagnose
python benchmarks/compare.py
python benchmarks/stability.py --seconds 240
python benchmarks/summarize.py
python benchmarks/process.py
node benchmarks/bindings.mjs --wasm
node benchmarks/batch.mjs
node benchmarks/browser.mjs
```

For the legacy comparison extract the original source and Windows native archives to separate trusted folders. Pass the extracted packages/python/logveil_local.py and logveil.exe paths as two positional arguments to `python benchmarks/python_sdk.py`. The CLI, SDK, browser and Python benchmarking programs print JSONL. To repeat the original unpinned runs invoke `cargo bench --locked -p logveil-core --bench records` three times in the extracted rc.1 project and once in the current tree. Avoid background builds while timing. On hosts without affinity support the comparison is unpinned. Repeat measurements with representative synthetic shapes, sustained concurrent traffic, multiple machines and controlled power states before setting performance budgets.
