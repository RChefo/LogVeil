# LogVeil 0.1.0-rc.2 · Phase 3

23 December 2026 · Local evaluation for RChefo · Unsigned and unpublished

**Recommendation** — evaluate privately with synthetic structured events. Keep public distribution on hold. No remote repository, release, registration, deployment or commit was created. The product name is final. Existing MIT metadata remains provisional.

[Install the local artifacts](INSTALL.md) · [Inspect rendered pages](gallery.html) · [Read the release checklist](../release.md) · [Measurement protocol](METHOD.md) · [Inspect the data](../../benchmarks/phase3)

## Engineering changes

| Area | Previous behavior | Candidate |
| --- | --- | --- |
| Execution | Synchronous engine, batches and pull-based adapters | Same fast path plus a separate Tokio processor with bounded parallelism, ordered output, drain and live policy replacement |
| Configuration | Compile per policy instance | Share immutable snapshots across readers. Validate complete updates before swapping, reject stale writers and keep the last valid policy on errors |
| Schema coverage | Built-in selectors and custom actions | [Ten editable presets](../../presets/README.md) covering REST, authentication, web, finance, healthcare, e-commerce, Discord, cloud, development and strict privacy |
| Ecosystem | Rust, CLI, Node, Python, WebAssembly and framework examples | Structured OpenTelemetry logs, Docker, local composite Action, Go, Java, Spring Boot and a desktop extension |
| Evaluation | Separate website and local tools | Live homepage, searchable guides, SDK examples, local installation selector, playground, benchmark explorer and downloadable local builds |

The [architecture](../../ARCHITECTURE.md) keeps one Rust implementation of policy semantics. Existing Node and Python call shapes remain available. Local compatibility aliases are for existing consumers. Use the scoped identifiers in new examples. Do not install a similarly named registry package.

### Policy and privacy boundaries

- [The async API](../runtime.md) takes one snapshot per explicit batch and one per completed stream frame. The default four workers share permits across clones. A batch admits up to 4,096 records with separate 16 MiB input and retained output budgets. Slow writes limit additional reads. Stop signals drain admitted work. The caller needs to bound concurrent requests and deal with stalled I/O.
- Complete policy files must be validated and atomically replaced from a trusted directory. Invalid updates cannot change the active revision. A syntactically valid partial configuration can still express an unintended policy. Old readers may finish after an update.
- The [churn check](../../benchmarks/phase3/churn.csv) took 38.901 s with deliberate reader delays. It verified 1,280,000 batch records and 100,000 ordered stream records while accepting 10,000 policy changes and rejecting 10,000 invalid and 10,000 stale writes. The check validates both sensitive fields against one revision per event and one revision for each complete batch.
- Error paths use fixed diagnostics. Statistics expose counts, sizes, timings or revision numbers. Logging and exporter guards stop recursive calls in the same context. The optional exporter reconstructs structured records and discards free-form bodies, original resources, scope, exception attributes and identifiers. Rejected exports fail closed. The caller controls any downstream exporter. No analytics, remote redaction or built-in telemetry were added.
- Field-based redaction cannot protect unknown keys, sensitive property names, free text, encoded values or all aliases. Masking deliberately preserves information. Explicit rules can override strict behavior. Use an application-level allowlist, strict mode, explicit record and depth limits, protected outputs and negative fixtures for every schema. No preset establishes compliance. The [security boundary](../../SECURITY.md) covers earlier writes, memory retention, third-party loggers and responsible reporting.

### Integration contracts

| Integration | Exercised behavior | Operational constraint |
| --- | --- | --- |
| [OpenTelemetry](../../integrations/opentelemetry/README.md) | Python SDK 1.46.2 in-memory exporter, projection, failures, recursion | Opt in, structured logs only. Traces and metrics are outside scope |
| [Docker](../../integrations/docker/README.md) | Two reloaded scratch images, non-root 65532, read-only root, all capabilities dropped, network disabled | ARM image assembled with Docker import after the legacy builder selected amd64. ARM execution used a read-only QEMU mount |
| [GitHub Actions](../../integrations/action/README.md) | Local Node and WASM runner, custom policies, workspace paths, exclusive output and counter metadata | Requires a trusted checkout with the generated engine. Hosted composite execution pending |
| [Go](../../integrations/go/README.md) | Client, concurrent calls, timeout/cancellation and field configuration | Go 1.23+ source. One trusted CLI process per client |
| [Java and Spring Boot](../../integrations/java/README.md) | Java 17 target, real Spring Boot 4.1.4 contexts, field settings, policy files, cleanup and failures | JDK 25 on Windows, JDK 21 under Linux. Java 17 itself untested. Inject the client and call it before logging |
| [Editor](../../extensions/vscode/README.md) | VSIX install, selected text preview, diff, NDJSON and custom fields on VS Code 1.151.1 | Desktop host only. Source shown intentionally in comparisons. Clipboard and native dialog interaction require manual review |

The Go and Java clients serialize one compact UTF-8 event per exchange. Use absolute executable and configuration paths. Replace a client after transport failure. The local extension processes data with WebAssembly, keeps previews in memory, inherits the host theme, reports counts and supports explicit copy, new-file export and clearing previews. Its local tests include refusing to overwrite an existing file. [Host evidence](editor.json) covers the installed VSIX using an isolated profile. No system clipboard was accessed during the host checks.

Chefo IDE was inspected read-only. The Electron manifest identifies 1.5.0-beta.9 with Theia 1.78.0, including plugin-ext, plugin-ext-vscode and vsx-registry. Its installed application-package API declares 1.146.0, above this extension's ^1.85.0 minimum. This is a plausible API match. Chefo was neither launched nor changed. Validate the VSIX on an isolated profile before promising support, especially WebAssembly, virtual document providers, diffs, clipboard and local save paths. See [Theia extension support](https://theia-ide.org/docs/user_install_vscode_extensions/) and [VS Code extension testing](https://code.visualstudio.com/api/working-with-extensions/testing-extension).

## Verification

Counts below describe tests in each suite. Some checks use the same synthetic vectors on several targets. They are not combined into a single total.

| Surface | Local evidence |
| --- | --- |
| Rust | 44 Windows workspace and documentation cases. 42 executable cases per Linux target. Formatting, locked builds and Clippy with warnings treated as errors passed |
| SDKs | 4 Node SDK tests, 5 WebAssembly and bridge tests, 12 Python SDK and logging tests, 3 OpenTelemetry tests. TypeScript, strict mypy, ESLint and production builds passed |
| Developers | All ten isolated sample projects exercised. Five framework tests, README and guide snippets checked. Unicode, Arabic, malformed inputs, limits, idempotence and non-mutation covered by shared or language-specific fixtures |
| Integrations | 3 Go tests plus vet, 5 Java client tests, 2 Spring Boot context tests, 2 local Action tests. Docker tested default processing, custom preset, bad record, missing file, invalid profile and three 10,000-event batches per image per run |
| Editor and workflows | 3 direct editor tests plus installed host exercise. Actionlint 1.7.12 and local YAML and SHA-pin checks passed. Hosted jobs were not dispatched |
| Browser | 13 scenarios per browser in Chromium, Firefox, WebKit and Microsoft Edge on Windows. All 52 passed. Checks include keyboard use, mobile layout, local processing, accessibility scans, documentation routes, copy/download and SDK previews |

### Coverage

| Measured component | Scope | Covered |
| --- | --- | --- |
| [Rust workspace](rust-coverage.json) | llvm-cov measured source lines | 1,162 / 1,219 · 95.32% |
| Rust breakdown | Core, config, CLI, runtime, WASM wrapper | 654/688, 101/101, 139/143, 223/240, 45/47 |
| [Binding code](binding-coverage.json) | Instrumented Rust lines loaded by Node and Python separately | 48/51 · 94.12% and 64/66 · 96.97% |
| JS SDK | Node coverage of emitted wrapper | 97.20% lines, 89.55% branches, 100% functions |
| Python | coverage.py SDK, OTel adapter and legacy shim | 213/217 statements · 98.16% |
| Go | Client package, excluding command example | 84.4% of statements |
| JVM | JaCoCo 0.8.14, client 66/74 and Spring 4/4 | 70/78 lines · 89.74% |

These measurements use different denominators. No code coverage figure is claimed for the whole repository, native branches on each platform, the site, editor UI or Docker. Remaining priorities include injected filesystem and transport failures, poisoned runtime locks, OS signal races, host dialogs, assistive technology and Java interruption paths. Automated accessibility checks cannot certify accessibility.

### Platform matrix

| Environment | Evidence | Artifacts in local bundle |
| --- | --- | --- |
| Windows x64 | Native Windows 11. CLI, runtime, SDKs, WebAssembly, Go, Java, Spring, OTel, Action runner, VS Code, four browsers | Windows CLI, scoped Node tarball, CPython wheel and shared artifacts |
| Linux x64 | WSL on x64 hardware. CLI, Rust tests, Node, WASM, Python, OTel, Go, Java, Spring, Action and Docker | musl CLI, glibc Node, Linux wheel, amd64 image |
| Linux ARM64 | QEMU user mode under WSL. Same language clients and CLI tests, guest Node and Python, JVM interpreted, Docker with emulator mount | musl CLI, glibc Node, Linux wheel, arm64 image for evaluation |
| Windows ARM64 | MSVC target check, linked GNU LLVM CLI and inspected PE header | Withheld. No native execution |
| macOS Intel | Cross-linked CLI, Mach-O header inspected | Withheld. No Apple SDK or execution |
| macOS Apple Silicon | Cross-linked CLI, Mach-O header inspected | Withheld. No Apple SDK or execution |

See [target headers and digests](cli-builds.json). The cross-linker reported missing xcrun and macOS SDK discovery. This warning remains open. Native macOS jobs explicitly resolve SDKROOT with xcrun. [Checks](../../.github/workflows/checks.yml) and [manual candidate staging](../../.github/workflows/candidate.yml) cover six native runner labels with separate Linux container jobs in Checks. No remote workflow run was authorized. Recheck [runner availability](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) and required toolchains on the intended account.

## Performance and sustained operation

Both uninterrupted 7,200-second Python runs passed. Each used the native Rust binding, the same mixed Arabic and nested fixture batch and 720 ten-second samples. Every returned record and every batch count was checked. Expected rejections below refer to separate malformed inputs. An earlier interrupted pair was archived separately and contributes no time or records to this table.

| Continuous workload | [Phase 2](../../benchmarks/phase3/soak.jsonl) | [rc.2](../../benchmarks/phase3/soak-rc2.jsonl) |
| --- | ---: | ---: |
| Elapsed | 7,200.020 s | 7,200.020 s |
| Verified records | 3,739,272,064 | 3,746,802,304 |
| Records/s | 519,342 | 520,388 |
| Malformed inputs safely rejected | 28,165 | 28,219 |
| Unexpected errors | 0 | 0 |
| CPU, one logical processor basis | 96.73% | 96.72% |
| Median interval batch p50 / p95 / p99, µs | 278.85 / 322.10 / 385.50 | 278.50 / 322.00 / 384.05 |
| Median RSS, first → last minute, MiB | 25.258 → 24.910 | 25.512 → 25.457 |
| Windows peak working set | 25.910 MiB | 25.949 MiB |
| Handles / threads | 149–151 / 1–6 | 149–151 / 1–6 |
| Mean rate, first → final ten minutes | 519,703 → 522,754 | 519,892 → 524,880 |

No sustained growth was evident in these measurements. The longest sampling interval was 10.072 s. This test exercises the Python batch path. It does not establish the same resource behavior for every integration. The [method and costs](METHOD.md) explain timing, workload, allocation counts, the buffer and LTO experiments and adapter overhead. [Recomputed aggregate data](../../benchmarks/phase3/summary.json) includes sample variance and all timing columns.

### Paired core and CLI

Nine alternating million-event processes per version and shape, with 50,000 warm-ups, were repeated after both sustained workloads finished. Each rate is the median of nine. The CPU affinity, input, policy and harness matched. No sample was discarded. CV is the sample standard deviation divided by the mean. The p50, p95 and p99 columns are medians of separate per-process latency percentiles.

| [Repeat](../../benchmarks/phase3/repeat/throughput.csv) | Records/s | MB/s | CV | Mean ns | p50 / p95 / p99 ns |
| --- | ---: | ---: | ---: | ---: | ---: |
| Flat, Phase 2 | 1,298,412 | 172.689 | 3.37% | 770.2 | 800 / 900 / 1,400 |
| Flat, rc.2 | 1,330,268 | 176.926 | 11.12% | 751.7 | 800 / 800 / 800 |
| Nested, Phase 2 | 513,258 | 149.358 | 8.69% | 1,948.3 | 1,900 / 1,900 / 2,400 |
| Nested, rc.2 | 550,842 | 160.295 | 4.19% | 1,815.4 | 1,800 / 1,900 / 2,900 |

Earlier [concurrent runs](../../benchmarks/phase3/throughput.csv) produced 1,131,916 → 1,092,319 flat and 214,352 → 333,326 nested records/s, with CV between 11.71% and 29.17%. The Phase 2 study previously reported 1,347,299 flat and 542,078 nested records/s. All four core source files matched the Phase 2 snapshot. Allocation counts also matched. The repeat is consistent with retaining Phase 2 performance. The variation and higher nested tail latency give no basis for a general speedup claim.

The [runtime sweep](../../benchmarks/phase3/runtime.csv) includes cloning and checking results. With 2,048 records per batch and 1, 2, 4 and 8 workers, median rates were 534,903, 622,193, 1,071,117 and 1,583,255 records/s. At 128 records, the same settings produced 660,403, 719,546, 701,174 and 1,089,818 records/s. More workers can cost throughput for smaller batches.

The [CLI repeat](../../benchmarks/phase3/repeat/cli.jsonl) measured Phase 2 → rc.2 at 1,031,668 → 1,004,990 records/s for a 134 MB file, with median peak working sets of 5,083,136 → 5,087,232 bytes. A single event including launch took 59.273 → 58.949 ms versus 8.351 → 8.238 ms during the first paired study. This instability affected both executables. For application events prefer an in-process SDK or reuse a client. Check local process launch latency before setting deadlines. A follow-up Windows launch diagnostic encountered one stalled rc.2 version process. The [guarded repeat](METHOD.md#windows-launch-diagnostic) completed all 248 timed launches. The high variance and exact cause of the stall remain open.

## Visual review

[Open the local gallery](gallery.html) for full-size images, or view the [desktop](screens/desktop-home.png), [tablet](screens/tablet-home.png) and [mobile](screens/mobile-home.png) homepages directly. [Measurements](screens/measurements.json) record route sizes. Chrome 159 rendered 57 images at 1440 × 960, 820 × 1180 and 390 × 844. Full-page captures extend beyond the first viewport. Tablet and phone widths were simulated in a desktop browser.

A centered introduction was compared with an output-first split view. The split view keeps the original green folded mark and places a working demo beside the introduction. Searchable documentation, copyable examples and SDK choices follow the same hierarchy. Local WebAssembly executes every browser preview. Selecting Go or Java changes the example code without running a compiler. Installation paths identify the unpublished status. The playground can take over the current demo in memory.

Later passes improved contrast during transitions, reduced motion, compact navigation, mobile input/output switching and room for dataset names. All ten documentation topics and the homepage, playground and benchmark routes were reviewed. Dark variants include all four main routes. The [desktop README](readme-desktop.png) and [mobile README](readme-mobile.png) use a local approximation of GitHub Markdown. GitHub itself was never updated. [Header artwork](../brand/header.png) and [social preview](../brand/preview.png) are local assets.

## Local distribution and owner decisions

1. Start with [installation and checksum verification](INSTALL.md). The bundle contains the full local source, docs, three CLI ZIPs, three platform-specific Node tarballs, three Python wheels, a WASM tarball, Go and Java sources, two JARs, OTel examples, a local Action, container recipe and two image archives, a VSIX, website, SBOM, dependency metadata, notices, provisional license and checksums. No updater or remote release exists. Use only the matching Node tarball. The wheels use CPython abi3 and platform-specific Linux tags. No manylinux compatibility is claimed.
2. The [rehearsal](../release.md) uses fresh consumers outside the checkout, offline dependency caches, a fresh Windows virtual environment, temporary Linux installation directories and explicit ARM emulation. Rebuilds of the extracted source use installed compilers and local caches. The packaged website is served only on loopback. The bundle checker compares the four packaged WASM payloads and both container payloads with their corresponding CLI archives. Local SHA-256 checksums detect changes and do not prove publisher identity.
3. [Registry probes](registry.json) found no visible listing for the selected identifiers. Public HTTP 404 responses cannot prove that registration will be allowed. The npm owner probe returned 401. Confirm [npm scope rights](https://docs.npmjs.com/about-scopes/), [PyPI normalization](https://packaging.python.org/en/latest/specifications/name-normalization/), crates.io names, the [Maven namespace](https://central.sonatype.org/register/namespace/), VS Code publisher and Go module ownership before any release. Choose a native npm platform strategy and intended distribution targets. LogVeil itself needs no further naming decision.
4. The [CycloneDX 1.6 inventory](sbom.cdx.json) contains 610 distinct third-party entries across 128 Cargo, 459 npm, 19 Maven and four Python components. It includes development and optional dependencies. The Go module uses the standard library. The document passed JSON Schema validation. It does not represent a per-artifact vulnerability assessment or include every compiler, OS component and external build cache. Review the [lockfile inventory](dependencies.csv) and [supplementary notices](optional-notices.txt) before redistribution. The busboy and streamsearch lockfile entries lack license metadata. Their installed license files identify MIT. Microsoft VSCE signing packages have separate tool terms. They are build dependencies outside the VSIX. Review MPL tooling and all transitive licenses again on final versions.
5. Decide [first-party licensing](../phase2/licensing.md), inbound contribution terms, private vulnerability reporting, signing, provenance and release support commitments. Dual MIT OR Apache-2.0 remains a reasonable Rust ecosystem option. No licensing change was applied. Plan a private pilot with synthetic events and a privacy review. Require successful native tests before broad platform claims.
6. Explicit owner authorization is required separately before committing, pushing, creating any repository, registering identifiers, uploading artifacts, starting remote CI, publishing a release or deploying the site. Verify the existing Git identity and authorized account first.
