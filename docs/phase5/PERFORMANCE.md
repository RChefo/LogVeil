# RC4 performance and stability

Measured on the same Windows 11 x64 workstation with a Ryzen 7 5700X, eight cores and sixteen logical CPUs. These synthetic, in-memory tests use Rust 1.94.1 release builds. The comparison pairs [RC3](https://github.com/RChefo/LogVeil/commit/8a15182fbc92b24dd791072e3a1feef31097f7ca) with the corrected RC4 runtime at [a8d623e](https://github.com/RChefo/LogVeil/commit/a8d623e9ab90792b0b3907ebd82e4d0dc841bd0b). The subsequent changes in [32bb422](https://github.com/RChefo/LogVeil/commit/32bb4228a5028751c8e013f446ae8eead41ef62c) affect packaging, validation and documentation. Versions stay local.

## Core

Each cell is a median across nine independently launched, alternating processes pinned to the same logical CPU. Each process warms up for 50,000 calls, times one million calls, then times 30,000 individual calls. Percentiles are medians of process percentiles. The timer has 100 ns steps on this host. Throughput counts input bytes in decimal MB. The mean time is elapsed time divided by records.

| Shape | Build | Records/s | MB/s | CPU | Mean ns | p50 / p95 / p99 ns | Rate CV |
| --- | --- | ---: | ---: | ---: | ---: | --- | ---: |
| Flat | RC3 | 1,377,861 | 183.256 | 99.1% | 725.8 | 700 / 800 / 800 | 0.81% |
| Flat | RC4 | 1,340,490 | 178.285 | 99.2% | 746.0 | 800 / 800 / 900 | 1.41% |
| Nested | RC3 | 570,991 | 166.159 | 99.6% | 1,751.3 | 1,700 / 1,800 / 1,800 | 6.26% |
| Nested | RC4 | 544,134 | 158.343 | 98.6% | 1,837.8 | 1,800 / 1,900 / 1,900 | 6.50% |

RC4 measured 2.7% lower flat and 4.7% lower nested throughput. The CLI, core and configuration source files are unchanged. The nested p99 difference here was 100 ns. Individual p99s reached 4,500 ns on RC3 and 3,700 ns on RC4. These data do not reproduce a consistent 500 ns increase. Build layout and shared host load remain possible factors. No tuning change is justified by this result alone.

[Raw results](../../benchmarks/phase5/throughput.csv) include separate unpinned scaling trials of 500,000 records with 10,000 warm-up calls. Filter to `pinned=1` for the table. The [instrumented build](../../benchmarks/phase5/allocations.csv) counted three allocations per record in both shapes, plus one reallocation per nested record. Both versions requested identical allocation sizes.

## Whole process

[Paired CLI results](../../benchmarks/phase5/cli.jsonl) cover 31 one-record stdin launches and seven runs per version from a million-line file to a new output file. The harness alternates execution order on one pinned logical CPU. Every output is checked outside the timed interval. Working set samples include process overhead.

| Median | RC3 | RC4 |
| --- | ---: | ---: |
| One record through process exit | 8.265 ms | 8.641 ms |
| File records/s | 1,093,840 | 1,081,000 |
| Peak working set | 5,029,888 B | 5,009,408 B |
| Sampled process CPU | 94.3% | 95.9% |

The [Windows control experiment](REVIEW.md#windows-startup) uses a separate process harness and different commands. Its timings cannot be combined with these samples.

### Independent repeat

After the sustained clients exited, the [second core series](../../benchmarks/phase5/repeat/throughput.csv) again measured a lower median for this RC4 probe executable. Flat throughput moved from 1,383,432 to 1,351,666 records/s and nested from 573,132 to 545,761. Nested p99s were again 1,800 and 1,900 ns. The isolated probe dependency lock changed only the LogVeil version, and the generated executable code sections had equal lengths but different digests. This is a repeatable difference between this pair of binaries. It does not establish a slower core algorithm. [Allocation counts](../../benchmarks/phase5/repeat/allocations.csv) matched exactly.

In the [second CLI series](../../benchmarks/phase5/repeat/cli.jsonl), file throughput moved from 1,131,585 to 1,148,278 records/s. Startup medians were 7.077 and 7.079 ms, and median peak working sets were 5,017,600 and 4,988,928 bytes. The CLI rate difference reversed direction. Use fresh paired builds and multiple machines before attributing a throughput change to an implementation.

## Asynchronous processing and integrations

The [batch sweep](../../benchmarks/phase5/async.csv) times five trials of 65,536 records per worker and batch combination. With four workers, median throughput was 1,731,718 records/s at 128 and 2,586,083 at 2,048. The [default consumer](REVIEW.md#runtime-investigation) also checks policy replacement, streams and ordering. The [final run](../../benchmarks/phase5/confirmed.json) completed 639,556,608 verified records in 600 seconds with 39,036 policy rotations. [Process samples](../../benchmarks/phase5/confirmed.csv) peaked at 24 threads and 7,897,088 resident bytes. The last sample had 21 threads. All 597 samples had 72 handles. These include Tokio and process overhead in addition to four processor workers.

| Workload | Median records/s | Scope |
| --- | ---: | --- |
| Node raw JSON | 720,557 | Rust via Node-API |
| Node object | 319,134 | Includes object conversion |
| WASM in Node | 632,792 | Module initialized before timing |
| Native Python | 995,195 | 128-record raw batches with output checks |
| Python OpenTelemetry | 89,830 | Projection, in-memory export and output checks |
| Local Action | 70,121 | Node launch, 10,000-line file and output checks |

[Node 24.19.0 samples](../../benchmarks/phase5/bindings.jsonl) use 5,000 warm-up calls and three 100,000-call trials. [Python 3.14 and Action samples](../../benchmarks/phase5/integrations.jsonl) use one warm-up and five trials. The workloads differ. Compare within a workload only.

## Persistent clients under load

The [supervisor](../../benchmarks/clients/watch.py) observed three separate processes concurrently for 600 seconds each on the same Windows host. Local package builds and installation tests also ran for part of the interval. This exercise checks continued progress, worker identity, output and termination under contention. Each client made sequential requests on one persistent connection. Latencies are medians of ten-second window p99 values for groups of 128 exchanges, or one paired batch and stream operation in the Rust harness. The latter uses a two-thread Tokio host, separate from the default consumer above.

| Harness | Verified records | Records/s | Window p99 | Peak sampled parent / CLI bytes | Exit |
| --- | ---: | ---: | ---: | ---: | --- |
| [Go](../../benchmarks/phase5/clients/go.csv) | 18,831,104 | 31,385 | 5,992 µs | 15,560,704 / 4,562,944 | [Clean](../../benchmarks/phase5/clients/go.json) |
| [Java](../../benchmarks/phase5/clients/java.csv) | 11,279,232 | 18,799 | 8,764.5 µs | 68,857,856 / 4,550,656 | [Clean](../../benchmarks/phase5/clients/java.json) |
| [Rust](../../benchmarks/phase5/clients/runtime.csv) | 504,587,520 | 840,979 | 823 µs | 7,585,792 / in process | [Clean](../../benchmarks/phase5/clients/runtime.json) |

The Rust harness completed 30,798 policy rotations. All three monitors verified exit. Final memory cells are empty where processes exited before sampling. No sustained run establishes a universal memory ceiling. Each report includes local binary fingerprints. The separately built hosted candidate archives have their own [digests](native.json).

## Reproduction

Use separate source checkouts. Build the probe with `cargo build --locked --release --manifest-path benchmarks/probe/Cargo.toml --target-dir ABSOLUTE_PATH` in each checkout. Set the target directories to `target/phase5-before` and `target/phase5-after` under the RC4 checkout. Build both again with `--features allocations` in the corresponding directories ending in `-alloc`. Install psutil in an isolated Python environment. From RC4, after building the SDKs and installing the local Python wheel with the OpenTelemetry dependencies, run these commands. Replace the CLI arguments with the two actual release executable paths.

```sh
python benchmarks/compare.py --phase5 --folder target/repeat
python benchmarks/cli_compare.py --phase5 RC3_CLI RC4_CLI
cargo run --release --locked -p logveil-runtime --example measure
node benchmarks/bindings.mjs --wasm
python benchmarks/integrations.py
```

The measurements used the existing paired harnesses with RC4 directory and CLI labels. The new `--phase5` switch selects those labels without editing the scripts. The benchmarks measure synthetic data on a shared machine and offer no guarantee for a particular service.
