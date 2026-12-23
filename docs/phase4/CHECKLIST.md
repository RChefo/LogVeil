# Release-readiness gates · 0.1.0-rc.3

**Decision** — Hold public distribution. Use synthetic data for private evaluation. A pass covers the specified environment only. This checklist is an engineering recommendation. Publication decisions belong to the owner.

## Public preview

| Gate | Status | Evidence or action |
| --- | --- | --- |
| Rust functionality and regression checks | PASSED | [Suite and coverage summary](REPORT.md). Locked tests, formatting, clippy, property cases, Arabic and nested values included. |
| Fail-closed processing | PASSED | [Scope and limitations](REVIEW.md). Negative tests cover errors, configuration, stale previews, logging, oversized and malformed records. |
| Persistent client startup and recovery | PASSED | [Synthetic failure matrix](lifecycle.jsonl). Six controlled modes per client, new client recovery and parent loss with a real worker. |
| Windows stall diagnosis and predictable startup | FAILED | [Startup traces](PERFORMANCE.md). Root cause of the original stall remains open. Independent launch stalls occurred during this review. Do not advertise a guaranteed launch deadline. |
| Tokio and client endurance | PASSED | [30-minute runs](../../benchmarks/phase4/sustained) and [final client repeats](../../benchmarks/phase4/final). No new two-hour claim. |
| Benchmark reproducibility | PASSED | [Method and results](PERFORMANCE.md). Paired raw data and original baseline replay. Host variation disclosed. |
| Supported offline installs | PASSED | [Installation instructions](INSTALL.md). See the post-package verification record next to the candidate. Only tested targets qualify. |
| Windows and Linux x64 | PASSED | Windows native and Linux x64 WSL CPU execution. Cross-built musl and GNU payloads exercised on Linux. |
| Linux ARM64 emulation | PASSED | QEMU user mode, including client tests and container CLI. Do not present as native. |
| Native ARM64 and macOS | BLOCKED | No ARM device or Apple SDK. [File headers](cli-builds.json) and target checks alone are insufficient. Withhold those native support claims. |
| Web, examples and README | PASSED | [Rendered gallery](gallery.html), [README desktop](readme-desktop.png), [mobile](readme-mobile.png), [test scope](REPORT.md). |
| VS Code and Chefo workflows | PASSED | [VS Code host](editor.json) and [Chefo captures](REVIEW.md). Isolated VSIX installation, activation, preview, comparison, rules, export, refusal and removal. |
| Native system clipboard transfer | BLOCKED | Command payload verified in memory. A disposable desktop with independent clipboard access is needed for host-level assertions. |
| Dependency and license inventory | PASSED | [Review](REVIEW.md), [CycloneDX](sbom.cdx.json), [notices](optional-notices.txt), [declarations](dependencies.csv). Includes dev tools and limitations. |
| Source and release hygiene | PASSED | [Checker](../../scripts/check_bundle.py), [nested payload scan](../../scripts/check_paths.py), [regressions](../../scripts/test_release.py). SHA-256 covers every artifact other than the manifest. |
| Workflow syntax and pins | PASSED | Local actionlint, YAML and full commit pin checks for [checks](../../.github/workflows/checks.yml) and [candidate](../../.github/workflows/candidate.yml). |
| Hosted workflows | BLOCKED | Requires an owner-approved repository and runner access. No hosted run requested. |
| Package lookup | PASSED | [Read-only results](registry.json). No public listing found for 16 identifiers. The npm owner endpoint required authentication. |
| Namespace and licensing | REQUIRES OWNER APPROVAL | Verify account permissions and choose [license terms](../phase2/licensing.md). Current MIT text is provisional. |
| Signing and provenance policy | REQUIRES OWNER APPROVAL | Select identity and trust mechanism. Sign final checksums in a protected environment and test verification with a separate trust store. |
| External distribution | REQUIRES OWNER APPROVAL | Approve exact artifacts and channels after reviewing the open launch risk. Keep private flags until authorized. |
| Registry upgrades and rollback of existing releases | NOT APPLICABLE | No LogVeil release was registered or distributed by this project. |

## Stable production release

| Gate | Status | Evidence or action |
| --- | --- | --- |
| Preview gate closure | FAILED | Windows launch behavior still unresolved. Preview approvals and platform coverage remain outstanding. |
| Reproducible startup and latency envelope | BLOCKED | Obtain a second clean Windows host with process traces and dedicated low-noise benchmark hosts. Repeat runtime and client endurance against signed builds. |
| Apple SDK discovery and native platform verification | BLOCKED | Use the matrix with installed Xcode, xcrun and SDKROOT on both Apple architectures. Obtain native Windows and Linux ARM64 runners. |
| Additional Windows runtimes | PASSED | [Runtime checks](COMPATIBILITY.md) include Node 22.13.0, CPython 3.10.11, Java 17 and VS Code 1.85.0. |
| Broader OS and device coverage | BLOCKED | Native Safari and physical ARM64 devices need separate verification. Desktop emulation and Playwright WebKit do not establish those results. |
| Independent defensive assessment | BLOCKED | This review is internal. External review requires an independent reviewer and permission to share material. |
| Signed artifacts and clean provenance verification | BLOCKED | No trusted signing infrastructure or signing authorization. Private keys never belong in this repository. |
| Stable API, maintenance and release policy | REQUIRES OWNER APPROVAL | Confirm target versions, disclosure contact, security response responsibilities, licensing and supported channels. |
| Production promotion | REQUIRES OWNER APPROVAL | Review a final candidate, sign, verify, stage a limited preview and collect compatibility evidence before stable promotion. |
| Regulatory certification | NOT APPLICABLE | No compliance claims are made. Operators remain responsible for their schemas, retention, access controls and regulatory obligations. |
