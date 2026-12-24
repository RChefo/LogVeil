# LogVeil for VS Code

Preview, compare and export redacted JSON or NDJSON with a bundled local Rust WebAssembly engine. This extension is a private evaluation package. No network service or telemetry is used.

Install the local VSIX with **Extensions → Install from VSIX**. Select one structured event or leave the selection empty for the active document. Choose **LogVeil** in the Command Palette or use the editor context menu. Preview opens a read-only virtual document. Compare shows the selected original alongside the result. Copy and Export run the current policy on the active selection. Export creates a new local file exclusively. A status message reports counts and elapsed time. Use Clear Virtual Previews to invalidate the in-memory views.

The application-level settings are `logveil.profile` (strict by default), `logveil.format` (auto detects .ndjson and .jsonl), `logveil.fields` and `logveil.rules`. Settings are user controlled. Example user settings:

```json
{
  "logveil.profile": "strict",
  "logveil.fields": ["badge"],
  "logveil.rules": [
    {"path":"users.*.internalId","action":{"type":"remove"}}
  ]
}
```

One selection at a time. Limits are 4 MiB of UTF-8 input, 1 MiB per event, 4,096 records, 64 containers and 8 MiB output. A malformed line rejects the selection. Fields inside arbitrary messages, unknown aliases and sensitive property names can pass through. Never include secrets in settings. Diff explicitly displays the source. VS Code, other extensions, clipboard history and exported files remain outside LogVeil's control. A failed disk write can leave a partial processed copy. Never edit an original based on unchecked output.

Build from the repository root with `npm run build:wasm`, `npm ci --prefix extensions/vscode` and `npm run package --prefix extensions/vscode` after generating the local notices. Run `npm test --prefix extensions/vscode` for engine and export checks. The desktop extension requires VS Code 1.85 or newer. Verify your exact host before relying on it. LogVeil is available under MIT OR Apache-2.0. See LICENSE.txt and THIRD-PARTY.txt.
