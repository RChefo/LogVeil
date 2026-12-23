# Additional Windows x64 runtime checks

24 December 2026. These isolated runs used the same RC3 code and SDK payloads as the [main review](REPORT.md). They check the documented lower bounds by version family. The local runtimes are excluded from distribution. Test versions are evidence of compatibility only. Use supported, patched tools in deployments.

| Runtime | Verification | Result |
| --- | --- | --- |
| Rust 1.88.0 MSVC | Separate rustup home and target directory. Ran `cargo +1.88.0 test --workspace --locked --offline` with the installed toolchain and a populated dependency cache. | 44 tests passed. The regular build used Rust 1.94.1. |
| [Node 22.13.0](https://nodejs.org/en/blog/release/v22.13.0) | Installed native and WASM tarballs from disk using npm offline in a fresh folder. Ran [the packaged SDK check](../../scripts/check_packaged.mjs) under the 22.13.0 executable. | Native and WASM outputs agreed. Malformed records were rejected. |
| [CPython 3.10.11](https://www.python.org/downloads/release/python-31011/) | Windows embeddable distribution, isolated module path, pip target directory and local wheels. Staged only test files and synthetic fixtures from the source archive. | 13 native tests and 3 OpenTelemetry tests passed. |
| Go 1.23.12 | Isolated Go toolchain and build cache. Tested the extracted module against the extracted CLI using `go test -cover -count=1 ./...` and `go run ./cmd/example`. | Four tests passed. Package statement coverage 82.5%, compared with 83.3% on Go 1.27.5. The example returned a redacted token and preserved ID. |
| [Zulu OpenJDK 17.0.21.1](https://www.azul.com/downloads/?version=java-17-lts) | Compiled the included example and tests using JDK 25 with `--release 17`. Ran the resulting code with Java 17, the packaged client and Spring JARs, JUnit and locally cached third-party dependencies. | Example and all 8 tests passed on Java 17. This verifies the runtime. Compilation with a JDK 17 compiler was not tested. |
| [VS Code 1.85.0](https://code.visualstudio.com/updates/v1_85) | Installed the candidate VSIX using separate user and extension directories. Ran [the host suite](../../extensions/vscode/tests/host.cjs) with the installed extension. | [Selection, comparison, custom fields, NDJSON and clearing passed](editor-minimum.json). |

## Runtime provenance

The SHA-256 values below identify the exact local test downloads. Node matched its published checksum. The Python archive matched the digest in the published Sigstore metadata. The Java download matched the Azul package metadata. The VS Code executable passed its Microsoft Authenticode check. The checks do not establish provenance for the unsigned LogVeil artifacts.

| Input | SHA-256 |
| --- | --- |
| Node Windows x64 executable | `364dbc8442f8d5c04fd4226bcfcf8e60d3268627eb1d7be214a91bb7d74cdbb9` |
| Python embeddable archive | `608619f8619075629c9c69f361352a0da6ed7e62f83a0e19c63e0ea32eb7629d` |
| Zulu 17 Windows x64 JRE archive | `7ac4b62ed405c724dfd5731442f77a655d0bfc8dd3e92921702292280aa75f55` |
| VS Code Windows x64 archive | `31170a98a417c70a54d0f83ee96067aafeaacfbbce317e080b619c1001f3b7a9` |
