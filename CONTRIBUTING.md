# Contributing

Read [the architecture](ARCHITECTURE.md), [privacy boundary](SECURITY.md) and [community guidelines](CODE_OF_CONDUCT.md). Keep examples synthetic and changes scoped. For new matching rules, describe false positives, interactions with profiles and behavior on a second pass.

## Start locally

Follow the [source build](README.md#build-the-workspace). Install optional test frameworks with `npm ci --prefix examples/integrations`. Rebuild the Node addon and wasm module after Rust changes. On a clean checkout run the following checks from the root.

```sh
cargo fmt --all --check
cargo fmt --manifest-path tools/wasm-build/Cargo.toml --check
cargo clippy --manifest-path tools/wasm-build/Cargo.toml --all-targets --locked -- -D warnings
cargo clippy --workspace --all-targets --locked -- -D warnings
cargo test --workspace --locked
cargo build --locked --release -p logveil-cli
npm run build:sdk
npm run check:sdk
npm run test:sdk
npm test --prefix examples/integrations
npm run build:wasm
npm run test:wasm
npm run test:action
npm ci --prefix extensions/vscode
npm test --prefix extensions/vscode
npm run package --prefix extensions/vscode
npm run lint
npm run build:web
npm run test:web
```

Build and install the [local wheel](docs/python.md), run `python -m unittest discover -s packages/python` and `python scripts/verify_samples.py`. Validate the copyable quick starts with `python scripts/verify_snippets.py`. Before the browser tests install engines with `npx playwright install chromium firefox webkit`. A locally installed Windows Edge is included automatically at its standard system path. Run `node scripts/phase4-views.mjs` with a locally installed Chrome after UI changes and inspect both themes. Format TypeScript and CSS with Prettier. Use [the shared vectors](tests/cases.json) for cross-language behavior.

Run `python -m pip install pyyaml markdown` for the local review tools. After editing the Phase 2 documents run `python scripts/review_report.py` and `python scripts/check_docs.py`. The static review uses local assets and links to the original source tree.

## Verify the ecosystem

Install the Python optional extra from the checkout with `python -m pip install "./packages/python[otel]"`. Use `python -m unittest discover -s integrations/opentelemetry` and `python -m mypy --strict packages/python/src`. Use a JDK 17+, Maven and Go 1.23+ with `python scripts/check_clients.py`. Follow the [Docker instructions](integrations/docker/README.md) for local container tests. Run the [VS Code host script](scripts/test-editor.ps1) only against an isolated installation. Its profile and extension directory live under .local.

For the dependency inventory run `python scripts/inventory.py`, then `mvn -f integrations/java/pom.xml verify dependency:tree -DoutputType=json -DoutputFile=target/dependencies.json` with LOGVEIL_BIN set. Finally run `python scripts/sbom.py` with the Python OTel extra installed. Check the optional Maven cache and schema options with --help. Review `target/audit/dependencies.csv`, `target/audit/sbom.cdx.json` and `target/audit/optional-notices.txt`. Keep the archived RC3 evidence unchanged. Keep build logs and dependency caches out of the source tree. Review [candidate procedures](docs/release.md) and [integration tests](docs/integrations.md).

## Review checklist

Preserve the input, verify idempotence and keep diagnostics independent of user text. Benchmark changes to hot paths with [the documented harness](BENCHMARKS.md). Keep handwritten Rust safe. Explain new dependencies and update lockfiles. Never introduce network access to the engine or send editor content to external services. Keep credentials and private data out of reports, screenshots and tests.

Use your own authorized Git identity. Write a concise commit subject describing the actual change. By submitting a contribution you agree to license it under [MIT](LICENSE-MIT) OR [Apache-2.0](LICENSE-APACHE), at the recipient’s option. Only submit work you have the right to license. Preserve third-party license and notice files.
