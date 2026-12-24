# Release candidate verification · LogVeil 0.1.0-rc.4

The starting point is [RC3](https://github.com/RChefo/LogVeil/commit/8a15182fbc92b24dd791072e3a1feef31097f7ca). This review uses synthetic events. The feature freeze remains in effect. No credential, production log, signing key or deployment is needed.

## Local verification after process recovery

Windows x64 completed 20 rounds of the rotating startup harness. Median launch-through-exit times were 19.775 ms for the minimal Rust control and 19.846 ms for the version command. Starting a client, exchanging two records and closing took a median 32.376 ms with Go and 118.097 ms with Java. The four maxima were 51.345, 21.716, 140.777 and 140.498 ms. All probes passed. This does not resolve the earlier stall.

The Windows workspace verification covered 1,240 of 1,298 instrumented lines (95.53%) in CLI, configuration, core, runtime and WASM Rust sources. It excludes native binding adapters and other languages. The client suites, 13 Python and three OpenTelemetry tests, ten standalone examples and documentation snippets passed. Linux x64 on WSL2 completed the Rust checks and 7,929,600 records in the 120-second consumer exercise.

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

## Editor checks

Fresh, separate copies of the local Chefo 1.5.0-beta.9 build and the 1.5.0-beta.4 installer payload ran with isolated user data, settings and extensions. The beta.4 installer matched the local release manifest SHA-256 `096af1c7aab8d927ba35b36db8074d930ea1e80a71e8ff9dc89c7be4f61648a2`. Automation chose synthetic file paths at the dialog boundary. Both hosts installed and activated the RC4 VSIX, registered six commands, compared JSON, applied a profile and custom field, displayed a light-theme NDJSON preview, exported two redacted lines and refused the existing path. Reloading after removal left zero LogVeil commands. The beta.4 run used F1 for the command palette after simulated shortcuts failed to move focus. Unsaved automation keystrokes were discarded. Synthetic source files remained unchanged.

Both Copy commands returned the expected 78-character redacted JSON with Arabic text through the Electron clipboard double. Windows denied creation of a separate window station. The harness did not read or replace the user's clipboard. The [Linux editor harness](../../scripts/test-editor-linux.sh) requires a private X server and an explicit opt-in. Its assertions must complete before counting a native clipboard pass. A result for one editor cannot certify another host.

## Workflow policy

Workflows require explicit dispatch. Use only standard GitHub-hosted runners for public source verification. The checks workflow can select a single native operating system. Its architecture gate inspects the runner, OS and runtime targets, with an additional translation check on macOS. Native validation requires finished jobs and recorded runtime evidence. Labels, successful dependency checks and cross-builds cannot establish that result. The [candidate workflow](../../.github/workflows/candidate.yml) stores short-lived unsigned review artifacts only.

The first npm dependency update job proposed TypeScript 7.1.2 at the root. The current TypeScript ESLint peer requirement is at least 4.8.4 and below 6.1.0. The root update rule excludes versions outside this upper bound until the linter can move with the compiler. Other npm directories are independent. All compiler, lint and integration tests remain enabled.

## Initial private checkpoint (historical)

| Area | Result | Evidence |
| --- | --- | --- |
| Private baseline | PASSED | GitHub returned private visibility, the intended owner, main and the [reviewed commit](https://github.com/RChefo/LogVeil/commit/8a15182fbc92b24dd791072e3a1feef31097f7ca). |
| Windows runtime | PASSED | [Independent consumer](../../benchmarks/phase5/fixed.json), workspace tests and Clippy completed locally. |
| Windows integrations | PASSED | Native release CLI, Go tests, Java and Spring verification and forced process failures completed before adding the new probe mode. |
| Web | PASSED | 60 browser checks passed across Chromium, Firefox, WebKit and Edge. The test runner reported 4.0 minutes. |
| Windows cause | BLOCKED | Captured an additional stalled process. The precise cause remains unknown. |
| Hosted platform tests | BLOCKED | Billing usage endpoint returned HTTP 404 with a missing user scope. Confirm included usage or a hard spending block before dispatch. |
| Dependency automation | FAILED | [Original npm job](https://github.com/RChefo/LogVeil/actions/runs/51457209370) reported an incompatible peer dependency. Verify the revised update rule on the next run. |
| Native clipboard | BLOCKED | OS-level isolation on Windows was denied. No Linux clipboard pass recorded at this checkpoint. |
| Remaining RC4 verification | BLOCKED | New shell launches stalled. Recheck the Windows probes, Linux exit status, editor host, wheel installation, native archive, workflow syntax and staged files before pushing. |
| Distribution | REQUIRES OWNER APPROVAL | Licensing, signing, package publication, deployment and releases require separate approval. |

The successful GitHub maintenance jobs were [Cargo](https://github.com/RChefo/LogVeil/actions/runs/51457209486), [Go](https://github.com/RChefo/LogVeil/actions/runs/51457210678), [Python](https://github.com/RChefo/LogVeil/actions/runs/51457210797), [Maven](https://github.com/RChefo/LogVeil/actions/runs/51457212947) and [Actions](https://github.com/RChefo/LogVeil/actions/runs/51457213050).
