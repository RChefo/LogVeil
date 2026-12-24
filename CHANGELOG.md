# Changelog

## 0.1.0-rc.4 · Public preview

- Offer LogVeil under MIT OR Apache-2.0 and preserve third-party notices.
- Verify the release manifest with Sigstore and GitHub artifact attestations. Include SDK packages, installation guidance and CycloneDX inventories.
- Serve the local WebAssembly playground and documentation from GitHub Pages.

- Stage the tested native packages, wheels, browser artifacts and Linux images in the consolidated workflow. Verify the hosted Apple Silicon architecture on a standard hosted image.
- Generate matching WebAssembly bindings from a dedicated lockfile. Include the generator in dependency checks.
- Compare retained binaries with clean builds and permutation controls. Keep the worker bounds unchanged.
- Bound worker threads inside the async processor, including policy reads. Keep admission cancellable and share capacity across clones.
- Exercise an independent default Tokio consumer, concurrent policy changes, cancellation and draining after closure.
- Add architecture checks, Windows process timing, isolated clipboard verification and unsigned native candidate inventory checks. Use manual dispatch for hosted validation.
- Support the Rust 1.100 atomic API change while keeping Rust 1.88 compatibility. Validate SDK installations through filesystem aliases.
- Remove hosted build directories from macOS library identifiers. Check unsigned candidates for checkout paths and require a clean source tree for the candidate workflow.

## 0.1.0-rc.3 · Private release candidate

- Wait for the CLI to validate its policy and respond before Go and Java clients accept records. Failed initialization now surfaces during construction. Discard failed requests and create a fresh client after a transport failure.
- Reject lossy string conversions in the Node and WASM interfaces and process arguments. Bound Python field enumeration. Create Unix CLI outputs with owner-only permissions.
- Cap the Tokio blocking pool in executable examples. Record sustained tests, process failures, tail latency and coverage separately.
- Invalidate cleared virtual previews in Chefo and VS Code. The original document stays intact.
- Refresh the extension packaging dependency, scrub local build paths and check the candidate against its manifest, notices and SBOM. This candidate remains unsigned and unpublished.

## 0.1.0-rc.2 · Local evaluation

- Add an optional Tokio processor with bounded parallel batches, ordered streams, graceful drain and revision-checked policy reloads.
- Add ten strict presets, a structured OpenTelemetry exporter, persistent Go and Java clients, Spring Boot auto-configuration, local Docker images and a composite GitHub Action.
- Ship a local VSIX with read-only preview, comparison, copy and exclusive export. Redesign the interactive homepage, installation guides and searchable documentation.
- Use local @rchefo/logveil, @rchefo/logveil-wasm and logveil-sdk artifacts. The product name remains LogVeil. Preserve the Python compatibility module and a private Node workspace alias.
- Keep the MIT decision provisional. No package or repository has been published.

## Unreleased · Phase 2 evaluation

- Transcode raw JSON in one validated pass. Add buffer reuse, aggregate statistics, bounded batches and pull-based streams.
- Add native Python bindings and typed logging API. Explicit legacy executable selection now fails closed.
- Add ten isolated consumers, repeatable benchmarks, multi-browser checks and coverage measurements.
- Keep the name, original visual design and provisional license pending review.

## 0.1.0-rc.1 · Unreleased

- Added a Rust engine with standard, strict and custom profiles, nested paths, masking, replacement and removal.
- Added bounded NDJSON streaming, configuration validation and exclusive file creation.
- Added Node bindings, a typed SDK, WebAssembly and a local browser playground.
- Added a Python logging adapter, framework examples, shared fixtures and reproducible performance measurements.
- Avoided redundant normalization allocations for canonical ASCII field names.
- Rejected ambiguous object keys, positional configuration sections and disabled privacy settings.

The candidate is local. No registry installation or hosted endpoint is available from this project.
