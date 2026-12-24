# Did the bounded pool slow the Rust core?

The earlier binaries still differ. Recompiling both revisions under controlled conditions changes the size and even direction of that gap. The synchronous probe links no Tokio runtime. Keep RC4's fixed workers and queue limits. The evidence does not justify a source optimization.

## Windows x64 measurements

Each cell is the median of twelve fresh processes on the same logical CPU. Rates use records per second, rounded to the nearest record. Percent changes use unrounded medians.

| Pair | Flat RC3 | Flat RC4 | Change | Nested RC3 | Nested RC4 | Change |
| --- | ---: | ---: | ---: | ---: | ---: | ---: |
| [Retained executables](../../benchmarks/phase6/retained.csv), 1.94.1 | 1,397,769 | 1,362,137 | −2.55% | 577,815 | 549,132 | −4.96% |
| [Clean A](../../benchmarks/phase6/rust194/rates.csv), 1.94.1 | 1,364,402 | 1,400,115 | +2.62% | 551,419 | 582,340 | +5.61% |
| [Clean B](../../benchmarks/phase6/path194/rates.csv), 1.94.1 | 1,357,476 | 1,351,227 | −0.46% | 547,495 | 544,034 | −0.63% |
| [Clean C](../../benchmarks/phase6/rust1100/rates.csv), 1.100.1 | 1,426,716 | 1,431,754 | +0.35% | 595,108 | 598,059 | +0.50% |

The [original comparison](../phase5/PERFORMANCE.md) measured −2.7% and −4.7%. Replaying the [same two files](../../benchmarks/phase6/retained.json) gave median nested p99 of 1,800 and 2,000 ns. Both measured 1,800 ns in C. This Windows timer has 100 ns steps. Per-process percentiles are sampled separately. Sub-percent differences here are too small to prefer either build.

## Controls

The [rebuild harness](../../benchmarks/revision_compare.py) extracts RC3 at `8a15182` and RC4 at `32bb422` from Git. It verifies identical source, fixtures, manifest settings and third-party versions. Only the first-party version differs in the workspace manifest and probe lock. An isolated tree and the same target path are reused for each pair with a fresh target directory, no incremental compilation, no inherited Rust flags and a locked offline release build.

Each clean experiment also builds both versions with the other's metadata. Within each experiment the PE executable code sections match byte for byte whenever the metadata matches. See the hashes for [A](../../benchmarks/phase6/rust194/builds.json), [B](../../benchmarks/phase6/path194/builds.json) and [C](../../benchmarks/phase6/rust1100/builds.json). A and B use the same Rust 1.94.1 toolchain and different checkout directories. Cargo's path fingerprint and the instruction hashes change between them. Rebuilding RC4 at the original checkout path reproduced the retained RC4 code hash `2c8bf8a035e6fd329ebfaf6e118cfe93670af323ace2a0b1fffbbdce701c7a11`.

This isolates sensitivity to build inputs. It does not identify a particular CPU or linker mechanism. Even identical code sections show some timing spread on this shared host. There is no basis for attributing the observed binary difference to the worker pool, selecting the fastest directory or presenting a guaranteed speedup.

## Reproduction

Windows 11 Pro, Ryzen 7 5700X, x86_64-pc-windows-msvc, CPU index 4. Use a full clone, Python with psutil, MSVC build tools and cached Cargo dependencies. Run the command with fresh paths under each indicated toolchain. Paths and host load affect absolute numbers.

```powershell
cargo fetch --locked --manifest-path benchmarks/probe/Cargo.toml
python benchmarks/revision_compare.py target/experiment-a
python benchmarks/revision_compare.py target/experiment-b
```

Every process warms up on 50,000 synthetic records, times one million flat (133 B) or nested (291 B) records on one thread and samples 30,000 calls for latency. The four builds rotate positions, alternating the first shape. Retained binaries used a balanced two-way order. The 336 trials include 48 retained and 288 clean trials, including controls. Use the variant column to exclude the two controls when reproducing the chart.
