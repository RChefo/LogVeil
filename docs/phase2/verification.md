# Phase 2 verification

[Recorded counts and coverage](verification.json) · [Binary headers and SHA-256](cli-builds.json) · [SDK binding coverage](binding-coverage.json)

The first local candidate recorded 26 Rust checks, three Python checks, four Node SDK tests, two Wasm tests, five framework tests and ten Chrome scenarios. This evaluation preserves those checks and reports separate scopes. Repeating scenarios under another runtime does not add distinct behaviors.

## Test scope

| Check | Result and scope |
| --- | --- |
| Rust on Windows | 36 passed with the workspace command including the doc test and host Wasm-wrapper test. No failures or ignored tests. fmt, strict Clippy, locked release CLI and rustdoc passed. |
| Rust on Linux | 34 core, configuration and CLI checks on each of x64 and emulated ARM64. Integration tests used the corresponding release CLI. |
| Node and Wasm | 4 SDK plus 5 Wasm/bridge checks on Windows and both Linux executions. Includes compiled Wasm, byte counts, failure reset, max depth 96, overflow rejection, backpressure and broken asynchronous input. |
| Python | 11 passed on Windows and both Linux executions. Covers installed wheel on Windows, native module loading on Linux, TOML, malformed input, shared vectors, unchanged source, lazy iteration, short writes, errors and eight-thread use. Strict mypy passed. |
| Developer workflows | Five shared integration tests and ten independent consumers passed on Windows. The snippet runner validated the README JSON pair, both example policy formats, README/API Rust and TypeScript, and the Python examples. Original Node, Python logging and Rust tracing scripts also ran. |
| Browser | Ten scenarios each in Chromium 161.0.8219.4, Firefox 162.0.1, WebKit 27.2 and Edge 159 on Windows. All 40 passed. Production build, TS checks and ESLint passed. |
| Privacy | Both editor themes checked by axe for home, docs, benchmarks and playground with the rule editor visible. Tests reject stale output after invalid input, check local storage, fail-closed Wasm loading, offline use, keyboard navigation and visible changes. Chromium/Edge read back clipboard text with CRLF normalized. Firefox/WebKit observe the argument after a real successful write. All four compare the exact download and displayed JSON. |
| Packaging | A pip-isolated build and a maturin environment build both succeeded. The wheel includes stubs, py.typed, notices and SBOM. The current local CLI/Node tarball passed extraction and native invocation. No uploads. |

The additional property test compares the streaming JSON visitor byte-for-byte to the Value path and checks counters and a second pass. Additional regressions cover escaped duplicates beneath selected parents, wide maps past the inline threshold, rejection after partial buffer writes, invalid path lengths and duplicate normalized selectors, CLI overrides, replacement expansion, previously successful lines, and concurrent streams with independent counts. The [performance study](performance.md) covers large workloads, memory and malformed probes.

## Coverage boundaries

| Target | Covered / total | Measurement |
| --- | ---: | --- |
| Core lib + JSON + pipeline + policy | 654 / 688 | LLVM lines, 95.06% |
| CLI | 139 / 143 | LLVM lines, 97.20% |
| Configuration | 101 / 101 | LLVM lines, 100% |
| Wasm wrapper in host test | 45 / 47 | LLVM lines, 95.74% |
| Combined host Rust | 939 / 979 | cargo-llvm-cov 0.9.4, 95.91% |
| N-API Rust | 48 / 51 | Separate instrumented DLL, 94.12% |
| PyO3 Rust | 64 / 66 | Separate instrumented DLL, 96.97% |
| Python SDK plus checkout compatibility module | 150 / 152 | coverage.py 7.18.0 statements, 98.68% |
| Emitted Node SDK runtime | 97.20% lines | Node test runner, 89.55% branches, 100% functions |

The host denominator is the Rust source files reported by LLVM, including any embedded unit tests. The two cdylib crates require instrumenting and loading actual host extensions. The separate probes run the existing SDK suites. Python and Node percentages measure their own wrappers. These denominators cannot be averaged. There is no browser JavaScript line-coverage figure or Wasm instruction coverage. Remaining gaps include OS failures, unreachable UTF-8 reconstruction guards, parser error formatting, some malformed report paths and Python's explicit executable argument rejection on the legacy function. Exercise real disk limits, assistive technology and long-running multi-tenant workloads before a stable release.

## Platform matrix

| OS and CPU | CLI | SDK execution | Qualification |
| --- | --- | --- | --- |
| Windows x64 | Native MSVC release and tests | Native Node 24.19.0 and CPython 3.14.3 wheel | Browser and example matrix on this host |
| Windows ARM64 | Linked PE via aarch64-pc-windows-gnullvm. Cargo check for MSVC | None | Cross-build only. No Windows ARM device or ARM MSVC runtime test. |
| Linux x64 | Cross-built musl ELF, ran under Kali WSL2 on x64 | GNU .so modules loaded in Node 24.19.0 and CPython 3.13.12 | CPU-native inside WSL2, no independent Linux machine |
| Linux ARM64 | Cross-built musl ELF, QEMU userspace in WSL2 | GNU modules ran with ARM64 Node 24.19.0 and Debian CPython 3.13.5 | Emulation using QEMU 10.0.13 and a local Debian trixie runtime. No hardware performance inference. |
| macOS Intel | x86_64 Mach-O linked and header checked | None | Cross-build only, missing xcrun/Apple SDK warning |
| macOS Apple Silicon | arm64 Mach-O linked and header checked | None | Cross-build only, missing xcrun/Apple SDK warning |

Zig 0.15.2 and cargo-zigbuild 0.25.0 linked the non-MSVC Windows, macOS CLI and Linux GNU extension experiments. The Linux CLI builds used rust-lld. A linked file with the correct CPU header does not establish runtime behavior, signing, loader compatibility or distributability. The Linux tests loaded the cross-built extensions directly. Only Windows used an installed wheel. Playwright WebKit on Windows does not establish Safari compatibility. No hosted CI runner was invoked.

## Reproduction

Follow [source build](../../README.md#build-the-workspace), [Python setup](../python.md) and [contributor checks](../../CONTRIBUTING.md). Install PyYAML for the documentation checker. For coverage, use a fresh output directory in the project and the active local Python environment.

```sh
rustup component add llvm-tools-preview
cargo install cargo-llvm-cov --locked --version 0.9.4
cargo llvm-cov --workspace --locked --summary-only --json --output-path target/coverage.json
cargo llvm-cov report --show-missing-lines
python -m pip install coverage
python -m coverage run --source=logveil_sdk,logveil_local -m unittest discover -s packages/python
python -m coverage report -m
node --experimental-test-coverage --test-coverage-include="**/packages/typescript/dist/index.js" --test tests/sdk.test.mjs tests/bridge.test.mjs
python scripts/coverage_bindings.py
python scripts/verify_snippets.py
python scripts/verify_samples.py
python scripts/check_docs.py
```

The binding coverage helper uses Windows x64 DLLs. For Linux Rust tests, build with `cargo test --locked --tests --no-run -p logveil-core -p logveil-config -p logveil-cli --target x86_64-unknown-linux-musl` or the corresponding aarch64 triple. Use a compatible linker and set LOGVEIL_TEST_BIN to the target's absolute release CLI path or a QEMU wrapper before running each generated test executable. For Linux extensions, set PYO3_CROSS=1, PYO3_CROSS_PYTHON_VERSION=3.10 and PYO3_BUILD_EXTENSION_MODULE=1 and run `cargo zigbuild --locked --release --target x86_64-unknown-linux-gnu -p logveil-node -p logveil-python` with the appropriate CPU. Test in a separate copy of the SDK package with the GNU module loaded as logveil.node or logveil_sdk/_native.so. Run the standard Python and Node suites there. On emulated Node use `--test-isolation=none` so tests run in the emulated process. Rebuild all six release CLI binaries before running `python scripts/check_platform_files.py`. The latter verifies headers only.
