# LogVeil 0.1.0-rc.3 engineering review

23–24 December 2026 · Local evaluation · Unpublished · Unsigned · Provisional license

RC3 is suitable for local evaluation with synthetic data. Hold external distribution. A past Windows startup stall remains unexplained, production platform evidence is incomplete and the ownership, signing and license decisions are still open. No repository, application, container, package or extension was published.

## Decisions and fixes

- Preserve the Rust engine, public name, programmatic interfaces and visual identity. No new integration or matching policy was introduced.
- Go and Java validate process readiness with an empty synthetic object before admitting user records. The configured timeout applies to startup and separately to each admitted exchange. Configuration rejection now occurs at construction. Internal probes do not count as user records. A delayed launch remains owned by its launcher. On failure discard the event and create a new client. There is no automatic replay. A blocked OS launch can still retain an internal thread until it returns.
- Refuse lossy Unicode arguments and malformed UTF-16 at JavaScript boundaries. Bound Python field enumeration. Restrict Unix CLI output permissions. Verify invalid updates leave the prior policy active. Explicitly bound Tokio's blocking pool in the runnable examples.
- Invalidate stale virtual documents in both tested editor hosts. Export is exclusive. Fix the packaging dependency identified during the advisory review. Remove machine-specific paths from Rust builds and wheel metadata. Validate source, versions, notices and nested payloads before handoff.
- Preserve the homepage and documentation layout. Refresh benchmark data from RC3, check every topic and SDK sample and refresh the [rendered gallery](gallery.html). The [desktop](readme-desktop.png) and [mobile](readme-mobile.png) README captures use local Markdown rendering. They approximate GitHub and have never been posted there.

## Verification

| Scope | Result | Evidence and limits |
| --- | --- | --- |
| Windows x64 Rust | 44 workspace tests passed | cargo fmt, clippy with warnings denied, locked tests and LLVM coverage. 1,164 of 1,221 instrumented lines across CLI, configuration, core, runtime and WASM, 95.33%. |
| Native binding Rust | Node 48/51 lines, Python 64/66 lines | Separate [instrumented DLL probes](binding-coverage.json). Do not add the denominators to claim repository coverage. |
| JS and editor | 4 SDK, 6 WASM and bridge, 2 Action, 3 VS Code unit and 5 framework tests passed | TypeScript check, ESLint, production build and installed VS Code [1.151.1](editor.json) and [1.85.0](editor-minimum.json). |
| Python and OpenTelemetry | 13 native and 3 exporter tests passed | [Module hash](python.json), CPython 3.14.3 and 3.10.11. Arabic, logging, exceptions, limits and invalid policies included. |
| Persistent clients | Go package coverage 83.3% of statements, 4 tests. Java client 6 tests plus Spring Boot 2 | Windows x64. JaCoCo covered 88 of 102 Java client lines and 4 of 4 Spring lines. [Controlled lifecycle results](lifecycle.jsonl) cover blocked readiness, invalid response, lost worker, partial output, stalled exchange, shutdown, recovery and abrupt parent exit. Zero remaining fixture workers. |
| Linux CPU execution | 45 Rust tests in x64 WSL including Unix file permissions | Native Linux compiler and Linux filesystem. Separate released musl CLI. Go, Java 21 and Spring tests ran against the local Linux CLI. |
| Linux ARM64 | 44 Rust tests plus Go, Java and Spring tests under QEMU | User-mode emulation. Host provided filesystem, kernel and process supervision. |
| Web | 60 Playwright cases passed, 15 per engine or channel | Chromium, Firefox, WebKit and installed Windows Edge. Widths 320, 360, 390, 768, 820, 900, 1024, 1280 and 1440 CSS pixels. Ten documentation topics, search, links, section navigation, keyboard, theme, previews, snippets, offline failure, formatting and download. Automated axe scans cannot establish complete accessibility. |
| Examples | Ten isolated consumers passed | Rust, tracing, Python, JS, TS, Express, Fastify, NestJS, Pino and Winston. The quick-start harness executed the README, API, Python, integrations and runtime snippets. A stuck Windows command interpreter required a fresh run. |
| Containers | Both saved images reloaded and tested | Non-root 65532, read-only, no network or added capabilities. Linux x64 on WSL and ARM64 under QEMU. A rehearsal caught stale ARM64 bytes. Both images were rebuilt and matched to the CLI contents. |
| Supply chain | 609 components, no remaining matched advisories in the checked sets | [Review and sources](REVIEW.md), [SBOM](sbom.cdx.json) and [registry probes](registry.json). Internal verification only. |

The test numbers are suite results, with cross-platform repetitions kept separate. There is no measured all-language coverage percentage.

## Evidence and access

The [full performance report](PERFORMANCE.md) includes the 240 version launches, original tail-latency replay, paired RC2/RC3 runs, process memory, per-binding figures and sustained tests. The 30-minute trials exercised 988,737,792 Rust, 27,470,848 Go and 28,695,680 Java records. Final five-minute checks against the packaged Windows CLI verified another 6,949,888 Go and 4,751,104 Java records. The previous two-hour native Python results remain historical.

See [additional runtime checks](COMPATIBILITY.md) for older versions, limits and test provenance. Use the [installation guide](INSTALL.md) for exact local filenames. Read the [editor evidence and privacy boundaries](REVIEW.md), [CLI cross-build metadata](cli-builds.json), [release checklist](CHECKLIST.md) and [candidate procedure](../release.md). Windows ARM64 and both macOS targets have no release binaries here. The Apple SDK warning remains unresolved outside an Apple development environment.

Checksums detect changes. They cannot identify a trusted origin. The post-package verification record is kept beside the candidate directory to avoid a circular digest. No package identifier was acquired. Public metadata had no listing for the proposed names. The npm user endpoint required authentication. Local GitHub authentication matched the requested owner. GitHub identity does not confer rights to registry namespaces.
