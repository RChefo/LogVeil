# Ten independent consumers

These examples use local packages. Build the Rust, Node and [Python](../../docs/python.md) artifacts locally. No example resolves a LogVeil package from a registry. External framework and build dependencies still need the corresponding registry or a populated cache.

From the repository root with a project Python environment active, run the following in a fresh checkout.

```sh
npm ci
npm run build:sdk
python -m pip wheel ./packages/python --no-deps --wheel-dir target/wheels
python scripts/verify_samples.py
```

The verifier runs two Cargo workspaces with their own lockfiles. It copies the built SDK and each Node project to a temporary directory outside the npm workspace, checks the file dependency, installs each locked graph separately and runs its assertions. TypeScript compiles with strict checking. Python runs in a separate virtual environment with an offline wheel install and isolated imports. All data is synthetic.

| Consumer | Entry | Observable check |
| --- | --- | --- |
| Rust | [main.rs](rust/src/main.rs) | Batch bytes, count and retained status |
| Rust tracing | [main.rs](tracing/src/main.rs) | Verify processed event before a tracing subscriber receives it |
| JavaScript | [main.mjs](javascript/main.mjs) | Async iteration and original event preservation |
| TypeScript | [main.ts](typescript/main.ts) | Typed policy, aggregate counts and output |
| Python | [main.py](python/main.py) | Captured standard logger output |
| Express | [main.mjs](express/main.mjs) | Middleware handles a local Supertest request |
| Fastify | [main.mjs](fastify/main.mjs) | onRequest hook with inject and automatic logging off |
| NestJS | [main.mjs](nestjs/main.mjs) | Global interceptor in a real Nest HTTP app |
| Pino | [main.mjs](pino/main.mjs) | Exact event decoded from the destination stream |
| Winston | [main.mjs](winston/main.mjs) | Structured metadata checked after JSON formatting |

For a single Node project, change into its directory and run `npm ci --ignore-scripts` followed by `npm test`. For Rust run `cargo run --locked` from the selected Rust directory. For Python use `python examples/standalone/python/main.py` from the root after local wheel installation. These projects use relative paths in this checkout. When moving a consumer, point its dependency at your trusted local build.
