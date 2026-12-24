# Local GitHub Action

Use the bundled action directory with Node 22.13+ and Bash on the runner. In the source checkout first build the browser engine using `npm ci` and `npm run build:wasm` with Rust, the wasm32-unknown-unknown target and the locked generator in `tools/wasm-build`. The prebuilt archive includes the module. Run `npm run test:action` from the checkout root.

```yaml
- uses: ./integrations/action
  id: redact
  with:
    input: examples/events.ndjson
    output: clean.ndjson
    config: examples/logveil.json
```

The action uses the local WebAssembly binary. Input, output and configuration must be workspace-relative. Select `format: json` for a single document. NDJSON is the default. Without an explicit JSON configuration the default profile is strict and the other supported profile is standard. A file replaces the profile. Input records default to 1 MiB. Configuration is capped at 64 KiB. Blank NDJSON lines are skipped. Successful runs expose only `records` and `changed` counters as step outputs.

Use a dedicated trusted workspace. The path checks assume no concurrent changes to the directory tree. Use an unused output path. On error the step fails and earlier processed lines can remain. Only consume the output after success. Never print an input or publish a failed job's workspace. A build step cannot retroactively redact CI logs. Unknown fields and free text may pass through. Local tests exercise the actual Node entrypoint. Hosted runner execution is pending.
