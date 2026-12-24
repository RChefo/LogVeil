# LogVeil 0.1.0-rc.4 · First public preview

Evaluate LogVeil with synthetic application events and tell us where a policy surprises you. This prerelease is for developer feedback. It carries no production, independent security assessment or compliance guarantee.

[Try the local WebAssembly engine](https://rchefo.github.io/LogVeil/#/playground) · [Install and verify downloads](https://github.com/RChefo/LogVeil/blob/v0.1.0-rc.4/INSTALL.md) · [Read the API guide](https://github.com/RChefo/LogVeil/blob/v0.1.0-rc.4/docs/api.md)

## What to try

- Redact JSON and stream NDJSON with the Rust CLI. Start with strict mode or adapt a policy preset to your event schema.
- Reuse a compiled policy across threads and exercise bounded asynchronous processing, ordered batches and atomic reloads.
- Compare the same structured event in the Node.js, Python and WebAssembly bindings. Test the Go and Java clients, Spring integration, OpenTelemetry adapter or local GitHub Action.
- Preview a JSON or NDJSON selection in VS Code before copying or exporting the result.

## Choose your download

The six CLI archives contain a native executable, example policy, synthetic events and a matching Node addon. The combined npm tarball contains all six bindings. Python wheels use version 0.1.0rc4. Use the RC4 VSIX for manual installs. The 0.1.4 Marketplace variant is the same preview under numeric version rules.

Verify SHA256SUMS.txt with its Sigstore bundle and check the GitHub attestation for your file before running it. Use logveil-source.zip for the attested source. The release includes CycloneDX inventories, dependency notices, documentation and two native Linux image archives.

## Known limitations

Field matching can miss secrets in unknown fields, keys, unstructured messages and embedded JSON strings. Standard mode retains email domains. Explicit rules can override strict defaults. Earlier sanitized NDJSON records may remain after an error. Never send the original event through a fallback logger. A preview or clipboard may be visible to other local software.

Native builds cover x64 and ARM64 on the tested Windows, Linux and macOS runners. System libraries and OS versions vary. Linux CLI and Node packages require glibc. The container uses musl. Sigstore authentication is separate from Windows Authenticode and Apple notarization.

Report problems with minimal synthetic inputs in [Issues](https://github.com/RChefo/LogVeil/issues). Follow the [private reporting guidance](https://github.com/RChefo/LogVeil/blob/v0.1.0-rc.4/SECURITY.md) for security concerns. LogVeil is available under MIT OR Apache-2.0.
