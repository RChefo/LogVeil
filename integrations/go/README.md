# LogVeil for Go

Use Go 1.23+ and the matching local Rust CLI. No external Go modules are required. This module is unpublished. From the repository root, build the CLI with `cargo build --release --locked -p logveil-cli`. Set `LOGVEIL_BIN` to the absolute path of the trusted binary. Use `$env:LOGVEIL_BIN=(Resolve-Path target/release/logveil.exe).Path` in PowerShell or `export LOGVEIL_BIN="$PWD/target/release/logveil"` on Linux.

```sh
go -C integrations/go test -count=1 -cover ./...
go -C integrations/go run ./cmd/example
go -C integrations/go test -bench=BenchmarkPipe -benchtime=10000x -benchmem
```

For a separate local application, add a replace directive pointing to this directory or the extracted Go bundle. Substitute your actual directory.

```go
require github.com/RChefo/LogVeil/integrations/go v0.0.0
replace github.com/RChefo/LogVeil/integrations/go => ../LogVeil/integrations/go
```

See [the executable example](cmd/example/main.go). Construct one `logveil.New(binary, logveil.Options{Fields: []string{"badge"}})` per trusted policy. Use `Redact(ctx, raw)` on compact single-line JSON objects or arrays. Use `Stats()` for accepted byte counts and failures after admission. Call `Close()` at shutdown and check its error. Callers may share a client. A request waits for the gate or context cancellation. One request is in flight at a time.

By default each instance runs a persistent local CLI with strict mode, ten-second I/O deadline and 1 MiB input limit. `MaxBytes` must be 1 to 16 MiB in bytes or zero for the default. `Config` takes an absolute TOML or JSON file path. Explicit `Profile` overrides the file, and `Fields` extends it. Field names appear in process arguments. Put rules in a trusted policy file. The CLI validates configuration before reading. `New` sends an empty object to confirm readiness under the configured deadline. Startup fails if the CLI exits, times out or returns anything other than an empty object. This internal probe is excluded from client statistics.

Discard the input on every error. `ErrSetup` indicates initialization failure, `ErrRejected` indicates cancellation or a rejected request and `ErrClosed` indicates a closed client. Timeout, invalid JSON or broken transport can terminate the worker. Recreate the client after an exchange failure. Output size is bounded and validated. Never configure an untrusted executable. Unknown fields and free text remain visible.
