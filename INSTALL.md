# Install LogVeil v0.1.0-rc.4

This is an evaluation build. Use synthetic events. Start with the [browser playground](https://rchefo.github.io/LogVeil/#/playground) or choose a verified [release asset](https://github.com/RChefo/LogVeil/releases/tag/v0.1.0-rc.4). The engine works locally. Avoid unrelated unscoped packages named logveil.

## Verify the download

Use a fresh directory and a current GitHub CLI and Cosign 3. The example uses Bash and GNU coreutils. On macOS substitute `shasum -a 256` for `sha256sum`. Download the selected file plus the checksum list and both verification bundles. The tag is protected against changes and deletion. For a pinned installation compare REV with the independently reviewed commit in the release notes.

```sh
set -eu
REPO=RChefo/LogVeil
TAG=v0.1.0-rc.4
FILE=logveil-0.1.0-rc.4-linux-x64.tar.gz
REV=$(gh api "repos/$REPO/commits/$TAG" --jq .sha)
gh release download "$TAG" -R "$REPO" -p "$FILE" -p SHA256SUMS.txt -p '*.sigstore.json'
cosign verify-blob SHA256SUMS.txt --bundle SHA256SUMS.sigstore.json \
  --certificate-identity "https://github.com/$REPO/.github/workflows/provenance.yml@refs/tags/$TAG" \
  --certificate-oidc-issuer https://token.actions.githubusercontent.com
for asset in SHA256SUMS.txt "$FILE"; do
  gh attestation verify "$asset" -R "$REPO" --bundle provenance.sigstore.json \
    --source-digest "$REV" --source-ref "refs/tags/$TAG" --deny-self-hosted-runners \
    --signer-workflow "$REPO/.github/workflows/provenance.yml"
done
awk -v file="$FILE" '$2 == file {print}' SHA256SUMS.txt | sha256sum -c -
```

Stop on any failure. Use the signed `logveil-source.zip` for the exact source archive. GitHub's automatic source downloads are generated separately. The signed manifest covers the staged files including revision.json, which records the unsigned build step. The detached bundles are generated afterwards. These checks authenticate provenance and integrity. They do not certify the code or replace a security review.

## CLI

Choose the suffix matching your machine. Windows uses `win32-x64` or `win32-arm64`, Linux with glibc uses `linux-x64` or `linux-arm64`, and macOS uses `darwin-x64` or `darwin-arm64`. Extract to a fresh directory. From the extracted folder run the native executable, using `.\logveil.exe` on Windows.

```sh
tar -xzf logveil-0.1.0-rc.4-linux-x64.tar.gz
cd logveil-0.1.0-rc.4-linux-x64
./logveil --version
./logveil redact events.ndjson -c logveil.toml --stats
```

Without a policy the CLI uses standard mode, including partial email masking. Pass `--profile strict` for complete replacement on known fields. Drop failed records. Review the [privacy limits](https://github.com/RChefo/LogVeil/blob/v0.1.0-rc.4/SECURITY.md).

## Public container

[GHCR](https://github.com/RChefo/LogVeil/pkgs/container/logveil) serves the Linux amd64 and ARM64 images. Both use strict mode by default. Run the example from the source tree with a POSIX shell. For immutable pulls replace the version tag with `@sha256:9de528312e09602ad3fc20d0e6423130e8a963c8c60d2a59e7082f609b3c8ecd` after the image name.

```sh
docker pull ghcr.io/rchefo/logveil:0.1.0-rc.4
docker run --rm -i --network none --read-only --cap-drop ALL ghcr.io/rchefo/logveil:0.1.0-rc.4 < examples/events.ndjson
```

## SDKs and integrations

Verify each file above before use. The following commands use local assets or the extracted source. They require no registry entry for LogVeil.

- **Node.js 22.13+ and TypeScript** — run `npm install --offline --ignore-scripts ./rchefo-logveil-0.1.0-rc.4.tgz`. Import `createRedactor` from `@rchefo/logveil`. The archive includes six native bindings.
- **WebAssembly** — run `npm install --offline --ignore-scripts ./rchefo-logveil-wasm-0.1.0-rc.4.tgz`. See the [tested module example](https://github.com/RChefo/LogVeil/blob/v0.1.0-rc.4/scripts/check_packaged.mjs).
- **CPython 3.10+** — place just the six wheels or your matching wheel in a directory named wheels. In a fresh virtual environment run `python -m pip install --no-index --find-links ./wheels logveil-sdk==0.1.0rc4`. Import `Redactor` from `logveil_sdk`. Optional OpenTelemetry dependencies require a separate install.
- **Rust** — from the extracted source run `cargo install --locked --path crates/logveil-cli`. For library use, point a path dependency to `crates/logveil-core`. The four crate files are source packages for inspection. They do not imply any registry installation.
- **VS Code** — run `code --install-extension ./logveil-0.1.0-rc.4.vsix`. Select JSON and invoke LogVeil from the Command Palette. The alternative Marketplace build uses numeric 0.1.4 with the prerelease flag. Install only one.
- **Docker** — load `logveil-amd64.tar` or `logveil-arm64.tar` with `docker load -i logveil-amd64.tar` for x64. Pipe NDJSON to `docker run --rm -i --pull=never --read-only --network none logveil:local`.
- **Go and Java** — unpack `logveil-go.zip` or `logveil-java.zip`, point LOGVEIL_BIN at the verified absolute CLI path and follow the included README. Java 17+ client and Spring adapter JARs are in lib. See the source for the optional OpenTelemetry adapter and the packaged local GitHub Action.

First-party code is available under MIT OR Apache-2.0. Retain the accompanying third-party notices.
