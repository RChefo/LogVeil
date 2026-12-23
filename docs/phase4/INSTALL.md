# LogVeil 0.1.0-rc.3 · local installation

Private, unsigned evaluation files. LogVeil is unpublished. MIT is provisional. Do not register or redistribute these artifacts. Use a new directory, synthetic inputs and the CLI built for the same release. Verify the local SHA-256 list before opening artifacts. This detects file changes and cannot authenticate a publisher. In PowerShell from the candidate directory run the following.

```powershell
Get-Content SHA256SUMS.txt | ForEach-Object {
  $digest, $file = $_ -split '  ', 2
  if ((Get-FileHash -Algorithm SHA256 -LiteralPath $file).Hash -ne $digest) { throw "Checksum mismatch" }
}
```

On Linux run `sha256sum -c SHA256SUMS.txt`. Leave the artifact directory unchanged and unpack each archive to a new location. Keep the adjacent provisional license and notices. These are platform-specific builds, with no updater or automatic downloads.

## CLI

Extract `logveil-cli-win32-x64.zip`, `logveil-cli-linux-x64.zip` or `logveil-cli-linux-arm64.zip`. From that folder run the following. Use `./logveil` in POSIX shells. Restore execute permission with `chmod +x logveil` if necessary.

```powershell
.\logveil.exe --version
.\logveil.exe validate-config --config logveil.toml
.\logveil.exe redact events.ndjson --config logveil.toml --stats
```

Stream NDJSON over stdin or pass `--format json` for a single event. Choose a new path for `--output`. Earlier processed lines can remain on failure. Drop the failed event. Never log the original or pass a failed file downstream.

## Node and WebAssembly

From a clean Node 22.13+ application run `npm install --offline --ignore-scripts --no-audit --no-fund ./logveil-node-win32-x64.tgz` after copying the matching archive there. Linux glibc builds use `logveil-node-linux-x64.tgz` or `logveil-node-linux-arm64.tgz`. No package downloads are required.

```js
import { createRedactor } from '@rchefo/logveil'
const redact = createRedactor({ mode: 'strict' })
console.log(redact({ token: 'DEMO', status: 200 }))
```

For WebAssembly use `npm install --offline --ignore-scripts --no-audit --no-fund ./rchefo-logveil-wasm-0.1.0-rc.3.tgz`. Use a bundler that serves the adjacent module file or pass the bytes explicitly. In Node ESM run the following.

```js
import { readFileSync } from 'node:fs'
import { Engine, initSync } from '@rchefo/logveil-wasm'
const url = new URL(import.meta.resolve('@rchefo/logveil-wasm/module.wasm'))
initSync({ module: readFileSync(url) })
const engine = new Engine('{"redaction":{"mode":"strict"}}')
try {
  console.log(engine.redact('{"token":"DEMO"}'))
} finally {
  engine.free()
}
```

## Python and OpenTelemetry

Use a fresh CPython 3.10+ virtual environment. Install exactly the wheel matching your interpreter and CPU. For Windows x64 run `python -m pip install --no-index ./logveil_sdk-0.1.0rc3-cp310-abi3-win_amd64.whl`. For Linux use the filename ending in `linux_x86_64.whl` or `linux_aarch64.whl`. These local Linux builds make no manylinux compatibility claim.

```python
from logveil_sdk import Redactor
print(Redactor(mode="strict").redact({"token": "DEMO"}))
```

For structured OpenTelemetry logs install the optional SDK dependency `opentelemetry-sdk>=1.46,<2`, extract `logveil-opentelemetry.zip` and run `python example.py` inside it. Use the enclosed README for lifecycle and projection details. Only the Python wheel is needed for the base logging helper.

## Additional integrations

- Set `LOGVEIL_BIN` to the CLI's absolute path. Extract `logveil-go.zip` and run `go test ./...` then `go run ./cmd/example`. Use Go 1.23+.
- Extract `logveil-java.zip` and run `java -cp lib/logveil-client-0.1.0-rc.3.jar Example.java` with a JDK 17+. The second JAR contains Spring Boot auto-configuration. Run `mvn verify` in the extracted directory for the complete client and Spring suites. Maven needs a populated cache or access to third-party dependencies.
- Extract `logveil-action.zip` as `integrations/action` in a trusted workflow checkout. Its README describes the local composite action. The bundled WebAssembly runner needs Node and Bash.
- Load `logveil-docker.tar` or `logveil-docker-arm64.tar` with `docker load -i FILE`. Pipe synthetic NDJSON to `docker run --pull=never --rm -i --network none --read-only --cap-drop ALL logveil:local`. Use `logveil:arm64` on Linux ARM64. The separate recipe archive targets the source checkout.
- Use **Extensions → Install from VSIX** in VS Code 1.85+ with `logveil-0.1.0-rc.3.vsix`. Select a JSON event and run **LogVeil: Preview Redacted JSON**. The comparison intentionally displays the original. Export creates a new file.
- Extract `logveil-web.zip` and serve its root with `python -m http.server 4173 --bind 127.0.0.1`. Open `http://127.0.0.1:4173/#/playground` or `#/docs`. Opening index.html directly cannot load the module reliably.
- The source archive contains the Cargo workspace, SDK sources, presets, tests, website and development instructions. Rebuild generated modules and native binaries before running examples. The documentation archive includes screenshots and measurements. Follow code links in the complete source tree.

Windows x64 and Linux x64 under WSL were exercised locally. Linux ARM64 checks used QEMU. No macOS or Windows ARM64 release binaries are offered. Field matching can miss aliases, free text, sensitive keys and JSON inside strings. Review every event schema and explicit rule before adoption.
