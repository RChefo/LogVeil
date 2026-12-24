# Candidate procedure

1. LogVeil is final. Recheck only the exact package identifiers, namespace permissions and trusted source location before any release. Confirm the intended owner and effective Git identity before any contribution.
2. Run [quality gates](../CONTRIBUTING.md) on a clean checkout. Verify the workspace, benchmark and example locks, third-party notices, compatibility and operating-system coverage. Confirm the version matches across manifests and the UI.
3. Build the release CLI and SDK. Run `node scripts/stage.mjs` to create an unsigned native tarball and SHA-256 file in target/candidates. The script extracts to an isolated subdirectory, processes the example stream and loads the unpacked addon. Run `python scripts/candidate.py` to verify the archive, inventory runtime Rust components and record unsigned build evidence. Use a clean checkout. Treat a modified tree as local evidence only. The manual candidate workflow retains verification artifacts for one day.
4. Before distribution, complete license and dependency review, establish private reporting, review data handling independently, verify [native evidence](phase5/native.json) against the intended source revision and decide on signing, provenance and supported architectures. Confirm clean source installs on each target.
5. Use synthetic fixtures for evaluation. Consider a tagged CLI preview after owner authorization. Keep SDK distribution local until the package scope and native platform strategy are approved. Keep all packages unpublished. Request separate owner approval before signing, package registration, a release or deployment.

The current source preview is 0.1.0-rc.4. First-party MIT metadata is provisional. The Python distribution uses the equivalent 0.1.0rc4 version. Run only on standard GitHub-hosted runners while the repository is public. The Checks workflow includes native package validation. Use the separate candidate workflow only when fresh binaries are needed. When a standard Apple Silicon runner cannot be assigned, dispatch Checks with `macos-26` or `xcode-27`. Keep a record of which OS actually executed each test. Build a wheel for each applicable platform and test it from a fresh environment. Inspect archived notices and the wheel SBOM.

Before signing, match each archive digest to the source revision, runner architecture and run attempt. Rebuild any modified input. Review platform-specific notices, the [historical dependency inventory](phase4/dependencies.csv) and current lockfiles. The native SBOM covers normal Rust dependencies of the CLI and Node addon only. Checksums and build metadata are unsigned. Require an approved signing identity and independent verification of signatures and provenance before distribution. Neither workflow has write or identity-token permissions.

The native notice collector uses [the napi-rs license](licenses/napi-rs.txt) for four crates missing packaged license text. The upstream files were identical at [9536901](https://github.com/napi-rs/napi-rs/blob/9536901304ccc7bbaa9f5efb6dd68072edf8aeb0/LICENSE), [3aec61f](https://github.com/napi-rs/napi-rs/blob/3aec61ffbbb72d9da45dbd2a7b84dfb8aef3836b/LICENSE) and [d9cb526](https://github.com/napi-rs/napi-rs/blob/d9cb526c15e63ba30e06b4d169068c9854180595/LICENSE). Recheck at each upgrade.

## Identifiers

[Public metadata probes](phase4/registry.json) on 23 December 2026 returned 404 for the two scoped npm package names, the Python distribution, Rust workspace identifiers, Maven coordinates, Go proxy listing and VS Code extension identifier. This is evidence of no visible listing at that time. A 404 cannot establish availability, scope control or trademark rights. The npm account metadata request returned 401. Keep private flags and use local paths.

| Ecosystem | Local identifiers | Publication gate |
| --- | --- | --- |
| npm | @rchefo/logveil and @rchefo/logveil-wasm | Verify [scope](https://docs.npmjs.com/about-scopes/) access. Decide platform-specific packages or a loader before publishing native code. Keep the unscoped compatibility alias local. |
| Python | logveil-sdk, imported as logveil_sdk | Verify [normalized project name](https://packaging.python.org/en/latest/specifications/name-normalization/) and wheel compatibility. The import logveil_local remains supported. |
| Rust | logveil-core, logveil-config, logveil-runtime, logveil-cli and private binding crates | Confirm ownership, publish order and semver path dependencies. Binary name is logveil. |
| Go | github.com/RChefo/LogVeil/integrations/go | Use local replace until the owner authorizes a module tag. |
| Java | io.github.rchefo / logveil-client, logveil-spring-boot, logveil-parent | Verify the [Maven namespace](https://central.sonatype.org/register/namespace/) before any staging. |
| Editor | rchefo.logveil | Confirm publisher identity, signing and the [VS Code distribution requirements](https://code.visualstudio.com/api/working-with-extensions/publishing-extension). |
| Docker and Actions | logveil:local, logveil:arm64 and a local action path | Use the source checkout. No image has been pushed or Action version tagged. |

## Rehearsal

The following legacy assembly sequence applies to RC3. For RC4 use the native candidate workflow and the [verification record](phase5/REVIEW.md) above. From a Windows x64 build host with matching Linux musl CLIs and GNU addons, build the website, extension, Maven reactor and all wheels. Generate notices before building packages. Save the tested local container tags to logveil-docker.tar and logveil-docker-arm64.tar in an isolated image directory. Run the dependency inventory and SBOM steps in [contributing](../CONTRIBUTING.md). Verify the CLI headers with scripts/check_platform_files.py. Keep the archived RC2 Python results for historical checks. RC3 requires the three half-hour runs and a repeated five-minute check of each persistent client against the final Windows executable. The Windows wheel must match the native module used by the Python tests. Build the Windows and Linux wheels under `target/phase4/win` and `target/phase4/linux` respectively. Map local Rust paths to neutral prefixes at compile time using `--remap-path-prefix` for the checkout, Cargo home and user home. The packager normalizes workspace IDs in unsigned wheel SBOMs, rebuilds RECORD hashes and rejects unexpected local sources.

The [offline installation guide](phase4/INSTALL.md) and `scripts/package_local.py` describe the archived RC3 delivery. That assembler requires the recorded RC3 build hashes. Never reuse its artifacts as evidence for the current release.

Run `python scripts/check_bundle.py DIRECTORY` on trusted local artifacts first. For a rehearsal add `--rehearsal`. This checks manifest completeness, ZIP checksums, wheel RECORD entries, private npm metadata, WebAssembly equality across four packages and the contents of both Docker images against their CLI archives. A full candidate also compares every documentation file against its source counterpart. A matching manifest provides no proof of origin.

Use `python scripts/verify_release.py DIRECTORY --wheelhouse WHEELHOUSE` with a cache of third-party dependencies for the Windows checks. Use `python3 scripts/verify_linux.py --help` for Linux and optional explicit emulation. These scripts expect trusted local archives, a populated offline cache and the same toolchain. The Linux harness runs npm through the target Node runtime and stages a matching wheel using the host pip with an explicit target. Recheck archives after any change. Candidate staging in GitHub Actions covers native CLI and Node only. The [native runner matrix](https://docs.github.com/en/actions/reference/runners/github-hosted-runners) still needs actual execution.

## Changes that need coordinated updates

The wasm-bindgen crate and binary must have matching versions. Change both the manifest and build documentation plus CI together. Regenerate the web module, run shared tests, and regenerate screenshots after visible behavior changes. Review the built-in field list as a public compatibility surface. Changes can reveal data or remove information that operators expect to keep.
