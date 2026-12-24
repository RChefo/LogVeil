# LogVeil roadmap

Each item includes its acceptance check. See [research](docs/research.md) and [architecture](ARCHITECTURE.md).

- [x] 01 Research and architecture — compare designs, check registries, specify failure boundaries.
- [x] 02 Rust engine — exercise policies, deep structures and limits.
- [x] 03 Configuration — validate both formats and reject unsafe settings.
- [x] 04 Native CLI — test pipes, files, backpressure and diagnostics.
- [x] 05 Node and TypeScript — build native bindings and check types.
- [x] 06 Verification and optimization — property tests, shared cases and measured tuning.
- [x] 07 WebAssembly — run the same cases through a compiled module.
- [x] 08 Playground — exercise editing, formatting and output actions locally.
- [x] 09 Brand and website — compare directions and iterate on browser renders.
- [x] 10 Documentation and repository — check examples and automation definitions.
- [x] 11 Quality gates — rerun native, SDK, browser and performance suites.
- [x] 12 Candidate — stage local artifacts and verify clean builds.

See the [Phase 2 checklist](docs/phase2/PROGRESS.md) and [decision record](docs/phase2/REPORT.md).

## After local review

- [x] Retain LogVeil and separate the public name from local package identifiers.
- [x] Add async processing, hot reload, ten policy presets and local editor and ecosystem integrations.
- [x] Complete the [RC3 local engineering review](docs/phase4/REPORT.md).
- [x] Complete the [RC4 native candidate build and archive review](docs/phase5/native.json).
- [ ] Resolve the [remaining preview and production gates](docs/phase5/REVIEW.md#publication-gates).
- [x] Review [Phase 3 verification](docs/phase3/PROGRESS.md) and candidate artifacts locally.
- [ ] Approve first-party license and inbound contribution terms.

- [ ] Resolve registry and trademark risk with the maintainer.
- [x] Verify [six native environments](docs/phase5/REVIEW.md#platform-checks) across the main matrix and Apple Silicon retry.
- [ ] Seek independent review of privacy guarantees and collect synthetic integration feedback.
- [ ] Require explicit owner approval for each publication channel.
