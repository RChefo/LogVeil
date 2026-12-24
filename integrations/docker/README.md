# LogVeil container

## Public container

[GHCR](https://github.com/RChefo/LogVeil/pkgs/container/logveil) serves the Linux amd64 and ARM64 images. Both use strict mode by default. Run the example from the source tree with a POSIX shell. For immutable pulls replace the version tag with `@sha256:9de528312e09602ad3fc20d0e6423130e8a963c8c60d2a59e7082f609b3c8ecd` after the image name.

```sh
docker pull ghcr.io/rchefo/logveil:0.1.0-rc.4
docker run --rm -i --network none --read-only --cap-drop ALL ghcr.io/rchefo/logveil:0.1.0-rc.4 < examples/events.ndjson
```

## Verified offline archives

The scratch image contains the static Rust CLI, ten presets and notices. It runs as 65532:65532. No shell, network client or package manager is included. Verify the [release archive](../../INSTALL.md) matching the host before loading it. The default command reads strict NDJSON from stdin.

```sh
docker load -i logveil-amd64.tar
docker run --pull=never --rm -i --network none --read-only --cap-drop ALL logveil:local < examples/events.ndjson
docker run --pull=never --rm -i --network none --read-only --cap-drop ALL logveil:local redact --config /presets/rest-api.json < examples/events.ndjson
```

These redirections use a POSIX shell. Linux ARM64 uses `logveil-arm64.tar` and the same `logveil:local` tag. Load one architecture at a time. Pass `redact --format json --profile strict` for a multiline document. To use a custom policy, bind-mount a file readable by the container user at a new read-only path and pass it with `--config`. No preset recognizes every environment name. Review custom fields before use. Capture exit status, keep stderr separate and discard output after failure. File or stream errors return 4, rejected records 3 and bad configuration or arguments 2.

## Build from source on Linux x64

Use a trusted Docker daemon and an unused local tag. From the repository root run the following.

```sh
rustup target add x86_64-unknown-linux-musl
CARGO_TARGET_X86_64_UNKNOWN_LINUX_MUSL_LINKER=rust-lld cargo build --locked --release --target x86_64-unknown-linux-musl -p logveil-cli
python3 integrations/docker/prepare.py --arch amd64
docker build --build-arg TARGETARCH=amd64 -t logveil:local target/docker-context
python3 integrations/docker/test.py
```

The preparer uses Node and Cargo to gather notices. For ARM64 substitute aarch64 and arm64 appropriately. On a daemon with a host-only legacy builder, `sh integrations/docker/import-arm64.sh` creates the same root filesystem from the prepared ARM64 context using Docker import. Test on ARM64 with `python3 integrations/docker/test.py logveil:arm64` or explicitly set `LOGVEIL_TEST_EMULATOR` to an absolute static QEMU aarch64 executable on the daemon host for emulated checks. The latter mounts the emulator read-only at runtime.
