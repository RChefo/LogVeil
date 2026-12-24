# Release candidate verification · LogVeil 0.1.0-rc.4

The starting point is [RC3](https://github.com/RChefo/LogVeil/commit/8a15182fbc92b24dd791072e3a1feef31097f7ca). This review uses synthetic events. The feature freeze remains in effect. No credential, production log, signing key or deployment is needed.

## Local verification after process recovery

Windows x64 completed 20 rounds of the rotating startup harness. Median launch-through-exit times were 19.775 ms for the minimal Rust control and 19.846 ms for the version command. Starting a client, exchanging two records and closing took a median 32.376 ms with Go and 118.097 ms with Java. The four maxima were 51.345, 21.716, 140.777 and 140.498 ms. All probes passed. This does not resolve the earlier stall.

The Windows workspace verification covered 1,242 of 1,300 instrumented lines (95.54%) in CLI, configuration, core, runtime and WASM Rust sources. It excludes native binding adapters and other languages. The client suites, 13 Python and three OpenTelemetry tests, ten standalone examples and documentation snippets passed. Linux x64 on WSL2 completed the Rust checks and 7,929,600 records in the 120-second consumer exercise.

VS Code 1.151.1 installed the 0.1.0-rc.4 VSIX in a disposable Linux x64 container with networking disabled. The host test read the exact expected replacement from a real Xvfb clipboard. This test leaves the host machine's clipboard untouched. Chefo clipboard observations remain limited to the Electron boundary.

## Runtime investigation

An independent [Cargo consumer](../../benchmarks/default-consumer/src/main.rs) uses the public API, `Options::default()` and an unmodified multithreaded Tokio runtime. It runs a 128-event batch and a 128-event NDJSON stream concurrently. Each iteration compares ordered outputs containing Arabic text, checks statistics and verifies policy replacement and rejection. The observer removes the Tokio worker environment override. Both builds ran on the same Windows x64 machine from a temporary working directory.

| Windows sample | Original RC3 | Fixed worker implementation |
| --- | ---: | ---: |
| Requested runtime | 600 s | 600 s |
| Last observer sample | 54.436 s | 600.021 s |
| Highest observed process thread count | 136 | 24 |
| Final sampled process threads | 136 | 21 |
| Last sampled handles | 191 | 72 |
| Last sampled resident bytes | 8,806,400 | 7,061,504 |
| Count at last complete reporting interval | 21,506,304 | 366,575,104 |
| Completion | Observer stopped above 128 threads | Passed |

See the [original samples](../../benchmarks/phase5/rc3.csv), [original report](../../benchmarks/phase5/rc3.json), [fixed samples](../../benchmarks/phase5/fixed.csv) and [fixed report](../../benchmarks/phase5/fixed.json). The second build used the corrected runtime before the manifest version bump. The observer totals include host threads. Sampling once a second can miss transient peaks. The measured rate of roughly 611,000 records per second includes the mixed workload, validation and scheduling. Latencies in the reports describe paired operations. Concurrent builds affected the desktop. The runs have different lengths and do not establish a speedup.

A [second ten-minute run](../../benchmarks/phase5/confirmed.json) on the RC4 build after the Rust 1.100 compatibility change completed 639,556,608 verified records and 39,036 rotations. The [observer](../../benchmarks/phase5/confirmed.csv) again saw a peak of 24 threads and an ending count of 21. All samples showed 72 handles. See [performance and sustained client measurements](PERFORMANCE.md).

RC3 limited submitted operations with a semaphore. Releasing a permit inside a blocking closure can allow the next submission before Tokio has returned the thread to its idle set. Tokio can retain idle threads. Limiting only the sample executable left library consumers exposed to thread growth. The independent run reproduced the growth. It did not instrument scheduler internals to attribute each thread creation to a specific handoff.

The processor now creates a fixed worker set. Its bounded channel and asynchronous admission permits cover executing and queued operations, including file reads. Cancelling a caller cannot release a running job's permit early. Dropping the last processor closes the queue. The workers drain accepted jobs and retire. The public API and per-record snapshot rules are unchanged. Reuse clones and bound upstream requests. A separate processor creates another pool. See [limits, cancellation and shutdown](../runtime.md).

To reproduce the current run, install psutil in a private environment and choose unused output names. On Windows append .exe to the executable.

```sh
cargo build --locked --release --manifest-path benchmarks/default-consumer/Cargo.toml --target-dir target/observer
python benchmarks/default-consumer/observe.py target/observer/release/logveil-default-consumer target/observer/sample --seconds 600
```

For RC3, copy the same consumer to a disposable checkout of the baseline, regenerate its separate lockfile offline with the RC3 path crates and verify dependency versions against the fixed run. Preserve the safety stop.

## Windows startup

The local Node test runner stalled while launching its test process. At the inspection point the child had 17 handles, one thread in the Initialized state, zero recorded CPU time and no populated module list. At 126.5 seconds the child still had one thread and zero CPU time. The CPU sample across logical processors ranged from 56.2% to 87.5%, with 47.3% memory use. These are point samples. They cannot identify disk pressure, a particular filter, runtime, scheduler or operating-system component as the cause.

After terminating only that confirmed test child the parent reported spawn EPERM. The original action assertions passed on the next run. This failure occurred before the test file began executing and outside the Rust CLI. Several later diagnostic shell launches also stalled. This supports investigating process creation separately from LogVeil processing. It does not prove a common cause for the [earlier startup incident](../phase4/REPORT.md).

Run `python scripts/check_clients.py`, `python scripts/check_lifecycle.py` and `python scripts/windows_startup.py` after the release CLI build. The Windows timing harness rotates the order of a minimal Rust control, the real version command and two clients. Each client starts a worker, completes two synthetic exchanges on one connection and closes it. Wall time includes host startup and shutdown. A subprocess communication timeout starts after process creation returns. CI also bounds the whole job. Compare with the [previous launch experiment](../../benchmarks/launch_control.py).

### Independent Windows comparison

Each row reports median / maximum milliseconds from 20 launches of each executable. All 400 probes succeeded, including two exchanges per Go and Java process. See [individual samples, system ranges and counter changes](../../benchmarks/phase5/windows.json).

| Host and revision | Rust control | CLI version | Go client | Java client |
| --- | ---: | ---: | ---: | ---: |
| Local x64, RC4 | 19.775 / 51.345 | 19.846 / 21.716 | 32.376 / 140.777 | 118.097 / 140.498 |
| [Hosted x64, a8d623e](https://github.com/RChefo/LogVeil/actions/runs/51562754966/job/159361790549) | 18.655 / 23.473 | 16.545 / 18.636 | 28.585 / 32.462 | 130.929 / 141.074 |
| [Hosted ARM64, a8d623e](https://github.com/RChefo/LogVeil/actions/runs/51562754966/job/159361790432) | 31.891 / 39.155 | 24.450 / 29.534 | 48.526 / 97.361 | 156.462 / 170.224 |
| [Hosted x64, 32bb422](https://github.com/RChefo/LogVeil/actions/runs/51564879464/job/159368870353) | 14.778 / 17.982 | 13.160 / 15.216 | 22.435 / 28.052 | 103.465 / 111.787 |
| [Hosted ARM64, 32bb422](https://github.com/RChefo/LogVeil/actions/runs/51564879464/job/159368870059) | 32.213 / 48.442 | 25.057 / 38.018 | 48.767 / 107.195 | 158.304 / 172.039 |

On the local workstation, CPU samples ranged from 20.7% to 54.7% and memory use from 35.6% to 36.5% in this successful run. Over the sampled interval the system recorded 762,880 read bytes, 47,649,280 write bytes and 229,768 context switches. Counter deltas say little about contention during a different launch. The slowest observed local Go creation took 111.972 ms before the process constructor returned. No CLI version probe approached the earlier stall. Keep the incident open for a process creation trace if it recurs. The first hosted jobs failed later in the example installer, after these probes had completed.

Both clients also passed the [lifecycle harness](../../scripts/check_lifecycle.py). It checks startup timeout, invalid probe, disappearing process, exchange timeout, partial response, delayed shutdown, recovery through a fresh client and child exit after parent termination. A failed request is never replayed automatically.

## Editor checks

Fresh, separate copies of the local Chefo 1.5.0-beta.9 build and the 1.5.0-beta.4 installer payload ran with isolated user data, settings and extensions. The beta.4 installer matched the local release manifest SHA-256 `096af1c7aab8d927ba35b36db8074d930ea1e80a71e8ff9dc89c7be4f61648a2`. Automation chose synthetic file paths at the dialog boundary. Both hosts installed and activated the RC4 VSIX, registered six commands, compared JSON, applied a profile and custom field, displayed a light-theme NDJSON preview, exported two redacted lines and refused the existing path. Reloading after removal left zero LogVeil commands. The beta.4 run used F1 for the command palette after simulated shortcuts failed to move focus. Unsaved automation keystrokes were discarded. Synthetic source files remained unchanged.

Both Copy commands returned the expected 78-character redacted JSON with Arabic text through the Electron clipboard double. Windows denied creation of a separate window station. The harness did not read or replace the user's clipboard. The [Linux editor harness](../../scripts/test-editor-linux.sh) requires a private X server and an explicit opt-in. Its assertions must complete before counting a native clipboard pass. A result for one editor cannot certify another host.

## Workflow policy

Workflows require explicit dispatch. Use only standard GitHub-hosted runners for public source verification. The checks workflow can select a single native operating system. Its architecture gate inspects the runner, OS and runtime targets, with an additional translation check on macOS. Native validation requires finished jobs and recorded runtime evidence. Labels, successful dependency checks and cross-builds cannot establish that result. The [candidate workflow](../../.github/workflows/candidate.yml) stores short-lived unsigned review artifacts only.

The first npm dependency update job proposed TypeScript 7.1.2 at the root. The current TypeScript ESLint peer requirement is at least 4.8.4 and below 6.1.0. The root update rule excludes versions outside this upper bound until the linter can move with the compiler. Other npm directories are independent. All compiler, lint and integration tests remain enabled.

## Source preview review

This is an internal engineering review. It does not constitute an independent security assessment, certification or compliance determination.

### Repository and automation

Before the visibility change the review included the complete staged tree, reachable history, remote branches, bot pull requests and comments, Actions logs, artifact and cache inventory, publication endpoints, PNG contents and metadata. Gitleaks and additional path, credential, file-type and identity checks found no unresolved sensitive content. All 14 available job logs were reviewed. There were no earlier Actions artifacts, caches, releases, deployments or tags. The existing Git author attribution was explicitly approved. History was preserved. After publication each corrective commit was screened again. No history was rewritten. The source is public. The license decision and registry distribution remain open. A further review of the hosted job logs and downloaded artifacts found no exposed credentials.

The [npm dependency update failure](https://github.com/RChefo/LogVeil/actions/runs/51457209370) cleared after the compatibility rule above. The [root update](https://github.com/RChefo/LogVeil/actions/runs/51561544000) and the other affected checks completed. No automatic dependency proposal was merged.

The [first native run](https://github.com/RChefo/LogVeil/actions/runs/51562178658) failed under Rust 1.100.1 because a deprecated atomic method triggered the warnings-as-errors gate. A checked compare-exchange loop preserves the limit on Rust 1.88 and 1.100.1. Local checks covered the nine runtime tests at the minimum version and all 46 workspace tests on the newer toolchain. The [second native run](https://github.com/RChefo/LogVeil/actions/runs/51562754966) showed that Windows and macOS temporary path aliases could reject the intended local SDK. The verifier now resolves the temporary root and checks actual filesystem identity before and after installation. All ten consumers also passed under a Windows junction.

[Initial candidate inspection](https://github.com/RChefo/LogVeil/actions/runs/51563384641) found a generic hosted build path in the Mach-O Node library identifier. The Node and Python builds now use relative install names on macOS. New tests cover hosted paths in UTF-8 and UTF-16. The earlier job output is superseded. Other jobs in the early runs were cancelled before a runner was allocated. GitHub's annotations cite Apple Silicon capacity.

### Verified archives

The [candidate run](https://github.com/RChefo/LogVeil/actions/runs/51564890341) passed all six jobs at [32bb422](https://github.com/RChefo/LogVeil/commit/32bb4228a5028751c8e013f446ae8eead41ef62c). Each runner built, extracted and ran the CLI and Node addon. Each checked the package version and redaction, then compared packed binaries with their build outputs. An independent download check matched GitHub artifact digests, archive checksums, lockfile hashes, source revision, clean build metadata and CycloneDX 1.6 schemas. All twelve native binary headers matched their target CPUs. Both macOS addons contain the new relative install name. The [per-platform manifest](native.json) links individual jobs, compiler versions and digests. The native inventories cover 63 runtime Rust components on Linux and macOS and 66 on Windows, including first-party components. They exclude build dependencies.

The host archives are unsigned and short lived. Hashes differ between jobs. The metadata ties each digest to its own build. No bit-for-bit reproducibility claim is made. Both macOS package runners resolved the installed macOS 15.5 SDK through Xcode 16.4. The SDK discovery warning from the earlier cross-build did not recur on these native runs.

A separate local installation rehearsal included 26 manifest entries. It exercised the Windows x64 CLI and SDK, a new Python environment and exporter, Go and Java clients, Spring, the Action and the extracted site. The offline source build succeeded after seeding a private npm cache from the lockfile. Offline installation still requires local toolchains, wheel and dependency caches. The review compared the WASM module across four packages and checked the two container filesystems against their corresponding Linux CLI archives. WSL2 executed Linux x64 installs on native x64 hardware. QEMU user mode also exercised ARM64 installs. Those local tests supplement the hosted native evidence.

### Dependency review

The source inventory includes the independent consumer. The 609-component local inventory passed the CycloneDX 1.6 JSON schema. Cargo audit checked both the workspace and independent consumer against 1,691 RustSec advisories. Ten npm lock contexts, 19 Maven components via OSV and four optional Python dependencies via pip-audit had no matched advisories on 24 December 2026. The advisory lookups used package metadata only. These are point-in-time results. See [regeneration instructions](../../CONTRIBUTING.md#verify-the-ecosystem).

The locked installation of the external wasm-bindgen CLI 0.2.130 warns about yanked transitive pins and future Rust incompatibility in buf_redux and multipart. These warnings concern the build tool's own dependency tree. Recheck the toolchain and matching bindings before a release. Keep dependency notices, the additional napi-rs license text and the proposed first-party terms under review.

### Platform checks

[Checks at 32bb422](https://github.com/RChefo/LogVeil/actions/runs/51564879464) include the Rust workspace, independent consumer, CLI, Node, raw WASM, Action, extension unit tests, Python wheel and OpenTelemetry, Go, Java, Spring Boot, process lifecycle tests, standalone installs and snippet verification. Each native job checks the runner, operating system and Rust, Node, Python, Go and Java architectures. macOS checks the SDK and rejects translated execution. GitHub reported ARM64 capacity constraints before assigning a runner to the macOS 15 integration job in [attempt one](https://github.com/RChefo/LogVeil/actions/runs/51564879464/attempts/1), [attempt two](https://github.com/RChefo/LogVeil/actions/runs/51564879464/attempts/2) and [attempt three](https://github.com/RChefo/LogVeil/actions/runs/51564879464/attempts/3). The [macOS 26 retry](https://github.com/RChefo/LogVeil/actions/runs/51567475196) had the same outcome. The eight successful jobs were retained. The two subsequent CI commits add standard macOS 26 and Xcode 27 targets. They leave the package source and test assertions unchanged.

The [Xcode 27 run](https://github.com/RChefo/LogVeil/actions/runs/51573866460) passed the full native integration job at [605f6b2](https://github.com/RChefo/LogVeil/commit/605f6b2e26d94d996b2086f05e4eedb299800c51). The runner reported Darwin 27.0.0, Xcode 27.1 and macOS SDK 27.0. Rust, Go, Java, Node and Python reported native ARM64. The Apple Silicon package run used macOS 15. The integration result on macOS 27 does not establish a full integration pass on macOS 15 or 26. The original matrix remains red. Together the linked jobs verify native execution on all six requested architectures.

Across these runs, the Go client package reported 82.5% to 83.3% statement coverage. This excludes the separate example command, which is exercised as an installation test. Each native job verified its Python wheel, the 13 Python tests and three OpenTelemetry tests, the client examples and lifecycle probes, WebAssembly and the local Action. The downloaded verification records for all six targets passed the native inventory schema and digest checks.

| Environment | Native package | Integration evidence |
| --- | --- | --- |
| Windows x64 | PASSED | [Windows Server 2025](https://github.com/RChefo/LogVeil/actions/runs/51564879464/job/159368870353) |
| Windows ARM64 | PASSED | [Windows 11](https://github.com/RChefo/LogVeil/actions/runs/51564879464/job/159368870059) |
| Linux x64 | PASSED | [Ubuntu](https://github.com/RChefo/LogVeil/actions/runs/51564879464/job/159368870215) and [Docker](https://github.com/RChefo/LogVeil/actions/runs/51564879464/job/159368870259) |
| Linux ARM64 | PASSED | [Ubuntu](https://github.com/RChefo/LogVeil/actions/runs/51564879464/job/159368870426) and [Docker](https://github.com/RChefo/LogVeil/actions/runs/51564879464/job/159368870166) |
| macOS Intel | PASSED | [macOS 15](https://github.com/RChefo/LogVeil/actions/runs/51564879464/job/159368870241) |
| macOS Apple Silicon | PASSED | [Xcode 27](https://github.com/RChefo/LogVeil/actions/runs/51573866460/job/159398919107) |

The [Ubuntu browser job](https://github.com/RChefo/LogVeil/actions/runs/51564879464/job/159368869374) passed 45 Playwright tests across Chromium, Firefox and WebKit. It also installed the VSIX, exercised an isolated clipboard and built the website. Windows passed 60 local browser checks including Edge. The browser and installed-editor jobs run separately from the native integration matrix.

### Publication gates

| Gate | Status | Evidence or next action |
| --- | --- | --- |
| Public source preview | PASSED | The reviewed history is public. The project remains a release candidate. |
| Native integration across six targets | PASSED | Five main jobs and the separate Apple Silicon run. |
| Single original integration matrix | FAILED | GitHub cancelled the unassigned macOS 15 ARM64 job for lack of capacity. |
| Native CLI and Node staging | PASSED | Six clean builds with verified checksums and unsigned provenance. |
| Thread limits and client shutdown | PASSED | [Paired results and sustained probes](PERFORMANCE.md). |
| Original Windows stall cause | BLOCKED | Capture a correlated process and scheduling trace if the incident recurs. |
| Native Windows clipboard in Chefo | BLOCKED | Requires an isolated interactive desktop. The Linux VS Code clipboard passed. |
| Independent security review | BLOCKED | Arrange external review before any production assurance claim. |
| Licensing and contributions | REQUIRES OWNER APPROVAL | Select first-party terms, review notices and decide inbound terms. |
| Signing and release | REQUIRES OWNER APPROVAL | Select signing identity and release scope, confirm package ownership and approve each channel separately. |
| Paid infrastructure | NOT APPLICABLE | Only standard public GitHub-hosted runners were selected. |

Read [release requirements](../release.md) before distributing any artifact. No official release, package registration or website deployment is part of this review.
