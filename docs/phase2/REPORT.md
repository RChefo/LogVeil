# LogVeil · Phase 2 delivery

**Private evaluation · 23 December 2026 · RChefo**
[Performance and raw evidence](performance.md) · [Verification](verification.md) · [Naming](naming.md) · [Screens](gallery.html) · [Design review](ux.md) · [Licensing](licensing.md) · [Dependency review](dependencies.md)

## Assessment

Ready for internal evaluation on synthetic data. Public release and production use should wait. The largest engineering gain came from removing the intermediate JSON tree on byte input. The largest integration gain came from moving Python into the same process as the application. The current limits are runtime verification on additional hardware, broader production-like workload diversity and independent review of privacy and release practices.

The existing repository remains local and uncommitted. There has been no remote publication, deployment, Git push, package registration, product rename or license finalization. The original rc.1 archives remain in delivery. The private source tree has moved beyond those binaries. Cargo, npm and UI identifiers still say rc.1. The local wheel carries a development version to distinguish it from the archived Python adapter. Do not distribute these artifacts as a coordinated release.

## Decisions pending

1. **Name.** The [32-name study](naming.md) combines the eight supplied names and 24 additional proposals. All eight supplied names had exact GitHub collisions. LogShroud and Redactra overlap the category. FieldShroud scored 23/25, LogDrape 22, TraceShroud and Redactloom 21. The top names had no exact public repository match or positive metadata response from npm, crates.io, PyPI, .com or .dev RDAP at lookup time. The matrix links to public endpoints and timestamped responses. Search visibility, reservation rules and trademark clearance are separate questions. FieldShroud is my first choice for clarity.
2. **Design.** Retain the original visual identity for review. [Fifteen captures](gallery.html) cover desktop, tablet and mobile, including the rules panel. [Three static studies](concepts.html) explore editorial, output-first and documentation-led approaches. I would prioritize faster access to output on small screens and a clear first run for each language.
3. **License.** The inherited MIT file and source metadata remain provisional. MIT is short and permissive. Apache-2.0 adds explicit patent terms and redistribution requirements. Dual MIT OR Apache-2.0 gives recipients a choice and requires consistent inbound terms and two license texts. I recommend considering the dual option after owner review. [Comparison and official texts](licensing.md).

![Original responsive layouts](screens/comparison.png)

## Before and after

| Area | Private rc.1 | Current evaluation |
| --- | --- | --- |
| Rust input | Owned tree then serialization | Validate and transcode once, borrow unescaped keys, reuse output memory, keep Value API |
| Compiled rules | Shared policies | Terminal field index for paths, ordered path precedence, normalized lookups |
| Streams and batches | CLI streaming | Reusable Rust pipeline, bounded all-or-error batches, Python binary and object streams, async Node iteration |
| Diagnostics | Redaction counts | Structured aggregate counts and bytes, explicit bounds and record/line failures. No field values in statistics. |
| Python | CLI subprocess per structured event | Native PyO3, maturin wheel, typed configuration, logging, batch, streaming and GIL release during processing |
| Tests | Windows and Linux x64, Chrome | Added emulated ARM Linux, Windows and macOS cross-builds, Firefox, WebKit, Edge, binding coverage and ten isolated consumers |
| Documentation | Source-first recipes | Executed quick starts, Python install and API, local dependency checks, measured limitations and review artifacts |

The [architecture](../../ARCHITECTURE.md) separates core, file configuration, CLI and adapters. [API behavior](../api.md) remains field-based. A selected parent hides its subtree, which is still validated. Invalid records return errors with no raw fallback. A stream can retain earlier clean lines or a partial clean write on sink failure. Avoid arbitrary exceptions, unbounded caller objects, raw keys or free text carrying secrets. Standard email masking reveals the domain. Explicit rules can override built-ins even under strict.

## Performance

The original 518,875 and 409,320 flat events/s differ by 21.11%. Three fresh runs of the unmodified benchmark on the archived code spanned 404,467 to 504,208/s. The historical evidence cannot isolate a cause. For the controlled comparison, the same harness ran nine new processes per shape per version, alternating order, with 50,000 warm-ups and one million timed calls each on logical CPU 4. The machine was a Ryzen 7 5700X on Windows 11, Rust 1.94.1.

| Synthetic workload | rc.1 | Phase 2 |
| --- | ---: | ---: |
| 133-byte flat Rust median records/s | 485,143 | 1,347,299 |
| 291-byte nested Rust median records/s | 180,719 | 542,078 |
| Flat allocation calls / bytes per record | 18 / 1,281 | 3 / 198 |
| Nested allocation calls / bytes per record | 59 / 5,461 | 3 / 682 |
| Flat p50 / p95 / p99 ns | 2,000 / 2,200 / 2,300 | 800 / 800 / 800 |
| CLI, 134 MB, one file pass | 2.07225 s | 0.85842 s |
| CLI observed peak working set | 5,206,016 B | 5,525,504 B |
| CLI startup median | 6.21 ms | 6.70 ms |
| Node raw / object records/s | 379,236 / 215,157 | 734,353 / 290,609 |
| Chrome flat / nested Wasm records/s | 423,729 / 170,882 | 683,060 / 317,360 |
| Python flat / nested objects/s | 140 / 145 | 165,514 / 89,933 |

The 1M/s aspiration was exceeded for this repeated simple fixture. It is not a general capacity guarantee. The new flat CV was 0.50% and nested CV was 1.13%. The measured CLI working set rose by 319,488 bytes and startup rose about 0.49 ms. Python medians use five 500-call trials per shape and the final wheel. The raw and browser observations use different protocols from Rust. See [measurements, warm-up experiments, soak, CPU, variance, percentiles and scaling](performance.md).

The final four-minute stability run checked each of 178,161,920 synthetic outputs and 241 malformed inputs. The Python process ranged from 25,210,880 to 25,292,800 bytes of sampled resident memory. This measures a shared engine with repeated mixed batches. Longer service soak tests and workload diversity remain release gates.

## Quality and compatibility

All 36 Windows Rust checks, 11 Python checks, 4 Node SDK checks, 5 Wasm and bridge checks, 5 framework checks, 10 isolated consumers and 40 browser executions passed. Rust fmt, Clippy with warnings denied, rustdoc, TypeScript, mypy, Ruff, ESLint, release builds and local archive checks passed. The documentation runner executes copyable snippets and checks the configuration examples. Fragmentary framework adapters have separate live integration tests.

Rust host coverage was 939/979 lines (95.91%). Separate instrumented DLL runs reached 48/51 N-API lines and 64/66 PyO3 lines. Python statement coverage was 150/152. The emitted Node wrapper reached 97.20% lines and 89.55% branches. [Test scope and remaining gaps](verification.md).

| Target | Verified locally |
| --- | --- |
| Windows x64 | Native CLI, Node, installed Python wheel, examples and four browsers |
| Linux x64 | 34 Rust tests in WSL2, 9 Node/Wasm checks and 11 Python checks using cross-built native extensions |
| Linux ARM64 | Same test scope under QEMU user emulation with an ARM64 runtime in WSL2 |
| Windows ARM64 | GNU LLVM CLI cross-linked, PE verified. MSVC type-checked only. No runtime test. |
| macOS Intel and Apple Silicon | Both CLI cross-builds linked, Mach-O CPUs verified. Missing Apple SDK warning. Neither executed. |

## Local use and evidence

From the root of the existing checkout, the following commands use the already built Windows artifacts.

```powershell
.\target\release\logveil.exe redact examples/events.ndjson --config examples/logveil.toml --stats
cargo run --locked -p logveil-core --example tracing
node examples/node.mjs
.\.local\py2\Scripts\python.exe examples/logging_example.py
npm run preview
```

For fresh builds use the [source instructions](../../README.md#build-the-workspace), [native Python steps](../python.md), [ten consumer projects](../../examples/standalone/README.md), [contributor checks](../../CONTRIBUTING.md) and [benchmark reproduction](performance.md#reproduction). Open the local preview URL and use `#/docs`, `#/playground` or `#/benchmarks`. Historical website measurements remain labeled rc.1.

- `crates/` contains core, config, CLI, Node, Python and Wasm. `packages/` holds TypeScript and the Python wheel source. `apps/web/` serves the UI.
- `benchmarks/phase2/` contains raw measurements. `docs/phase2/` contains decisions, renders and evidence. `scripts/` holds local build and verification helpers.
- `target/wheels/` contains the Windows wheel. `target/candidates/` contains temporary unsigned CLI/Node evaluation bundles. `delivery/` remains the original historical set.
- Additional Rust target libraries and llvm-tools-preview were installed for the host toolchain. The Python environment, Playwright browsers, Zig tool, Linux runtime extracts and QEMU were kept under ignored local directories. The runtime product does not require the research or QA tools.

## Release sequence

Keep the existing private evaluation while deciding the name, design and license. Recheck the final namespaces, document inbound terms, align version metadata, confirm a private reporting route and review dependency notices in each actual artifact. Run clean native Windows ARM64, macOS and Linux ARM64 builds with installed SDKs on physical hardware. Exercise supported interpreter and Node versions, longer varied workloads, disk pressure, screen readers and independent privacy review. Define artifact signing, provenance and rollback. Start with an explicitly approved CLI preview. Seek separate approval for repository publication, SDK registries, website deployment and any release upload.
