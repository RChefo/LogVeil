# Internal defensive review

Scope covers the local 0.1.0-rc.3 source tree and synthetic processing paths. This is an internal review. No external assessment, formal assurance or regulatory compliance is claimed.

## Data handling

| Surface | Behavior checked | Integration boundary |
| --- | --- | --- |
| Rust core and configuration | Reused policies, error and debug output, idempotence, resource limits, depth, Unicode, Arabic, masks, field removal and aliases | Payload sizes do not cap caller allocations. A matching field name is required. Keep secrets out of keys and rule literals. |
| Tokio | Atomic successful reload, stale writer and invalid configuration rejection, retained revision, ordered concurrent batches, slow writers, cancellation and drain | Bound upstream queues and the host blocking pool. A successful prefix may have been flushed before a later failure. |
| CLI and Docker | Output separate from statistics, exclusive file creation, Unix mode 0600, size and depth rejection, no raw fallback, strict scratch image under an unprivileged user | Prefer an access-controlled directory. Existing directory ACLs matter on Windows. Incomplete output can contain a processed prefix. |
| Node and TypeScript | Object preservation, string and raw input, batch output, malformed strings, counts and constant errors | Pass plain data. Custom getters and serialization hooks run in the application. JS numeric precision applies to object input. Prefer raw JSON for large integers. |
| Native Python | Single, batch and stream calls, bounded field enumeration, exception surfaces, logging filter and legacy module | Apply filters at every destination. Never send an exception, original LogRecord, traceback or arbitrary message through another handler. |
| OpenTelemetry | Projection of structured records, invalid-event handling, shutdown and batch forwarding | Use a dedicated provider. Separate exporters and unrelated span or resource attributes need independent review. |
| Go, Java and Spring | The caller selects a trusted local executable. No signature verification is built in. Empty-object readiness, failed startup, transport failures, concurrent calls, shutdown, counters and recovery | Use trusted absolute paths. Configuration flags may be visible in the process list. A malicious worker can return arbitrary content. Use policy files for private rules. |
| WASM, browser and Action | Same compiled engine, malformed UTF-16 checks, failed engine load, stale output, offline edits, local downloads, synthetic CI input and no raw fallback | Host pages, browser extensions, CI steps, artifacts, workspace files and operating-system history remain outside the engine. |
| Editors | Selected JSON, NDJSON, read-only virtual documents, clear, export exclusivity and generic failure notifications | Comparison intentionally shows the source. Clipboard, undo history, tabs, persisted editor backups and downloaded files can outlive the command. |

LogVeil has no telemetry path. Treat all outputs as confidential. Standard mode reveals some email characters and domain information. Strict mode reduces disclosure for recognized fields. It cannot identify arbitrary free text, encoded credentials, unknown names or sensitive content inside keys. Enforce schemas and review every new event field. A failed emission should increment a numeric counter or a constant error code on an independent sink. Avoid recursively logging the event, exception, configuration or stack. Never retry through an unfiltered path. Clearing an editor view cannot guarantee memory erasure.

## Dependency review

The [CycloneDX 1.6 inventory](sbom.cdx.json) passed schema validation with 609 third-party components across the workspace and tools. The [declarations](dependencies.csv) and [optional notices](optional-notices.txt) supplement the artifact-specific licenses. Cargo dependencies include dual and permissive licenses, plus exceptions recorded per component. Do not infer permission to redistribute every development tool.

- Cargo audit checked the workspace lock against 1,689 RustSec advisories at database revision `6c06395c4661f1b5e775137d274fe4a5b7bab578`. No matched vulnerabilities. See [RustSec](https://rustsec.org/).
- npm audit covered ten lockfile contexts. The first pass found two moderate minimatch issues through VSCE packaging dependencies, [GHSA-g3hv-75wg-m249](https://github.com/advisories/GHSA-g3hv-75wg-m249) and [GHSA-c859-jr93-m5j4](https://github.com/advisories/GHSA-c859-jr93-m5j4). Replaced the affected resolution with 11.0.22. The final lockfile audits and a bulk check of 439 public npm names found no reported issues.
- [OSV batch queries](https://docs.osv.dev/api/post-v1-querybatch/) returned no matches for 19 Maven components. pip-audit returned no known vulnerabilities for the four inventoried Python dependency versions. [govulncheck](https://go.dev/security/vuln/) reported none for the Go integration. These checks use public package identifiers and versions. They cannot detect unpublished issues, malicious artifacts or all platform-specific risks.
- The npm inventory flags busboy and streamsearch for manual inspection. Installed LICENSE files identify both as MIT. The SBOM builder checks them before recording the resolution. Ten @vscode/vsce-sign tool entries refer to separate Microsoft license files. Keep signing tools outside the distributed extension. Recheck third-party terms and notice completeness before redistribution. The first-party [license](../../LICENSE) remains provisional.

## Packaging boundary

Compiler remapping removes local checkout and Cargo registry prefixes from released native code and WASM. Wheel SBOM workspace references use package identifiers. The packager recomputes the unsigned RECORD index. [Regression checks](../../scripts/test_release.py) exercise reference consistency and nested archive detection. The [bundle checker](../../scripts/check_bundle.py) verifies checksums, source metadata, private packages, extension identity, wheel hashes, JAR names, Docker contents and WASM equality. The [path checker](../../scripts/check_paths.py) scans nested archives for known local path forms and private filenames without extracting them. These targeted checks cannot recognize every possible secret. Review the exact source list and rescan before any external release.

## Chefo editor evidence

An isolated copy of Chefo IDE 1.5.0-beta.3 ran the existing RC2 VSIX and the rebuilt RC3 VSIX. Tests used disposable workspace, profile, settings and extension storage. The original Chefo source and user settings were left untouched. The RC2 host retained stale text when a virtual provider returned an empty string. RC3 returns an inert space for missing content and requests closure of LogVeil previews. The original source stayed open.

| Flow | Rendered evidence |
| --- | --- |
| Install, activate and inspect commands | [Installation](chefo/install.png), [all six commands](chefo/palette.png), [context menu](chefo/context.png) |
| Compare selected JSON, retain Arabic and clear | [Dark diff](chefo/compare.png), [clear](chefo/clear.png) |
| Change strict to standard and configure an additional ID field | [Profile](chefo/profile.png), [custom fields](chefo/custom.png) |
| Light theme, NDJSON, export and refusal to overwrite | [Stream](chefo/stream.png), [export](chefo/export.png), [refusal](chefo/overwrite.png) |
| Remove and reload | [Installed](chefo/installed.png), [uninstall](chefo/uninstall.png), [zero matching commands](chefo/removed.png) |

Automation selected synthetic paths at the file dialog boundary. Real filesystem writes and the second export refusal were exercised. The Copy command produced the expected 78-character JSON including Arabic, masked email and redacted token through an in-memory Electron clipboard. Native clipboard integration is unverified. Test it in a disposable desktop session without user history. Browser automation used a clipboard double too. On an isolated test desktop `LOGVEIL_PRIVATE_DESKTOP=1` enables the native browser write test. See also the [installed VS Code host result](editor.json).
