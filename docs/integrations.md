# Integration recipes

Build the SDK first with `npm ci` and `npm run build:sdk`. From the root, run `npm ci --prefix examples/integrations` then `npm test --prefix examples/integrations`. These dependencies stay out of the engine and browser. [Adapters](../examples/integrations/adapters.mjs) and [executable examples](../examples/integrations/integration.test.mjs) use synthetic local requests. The following snippets import those adapters. A write callback receives an already processed event.

## Distribution guides

All components are local and unpublished. Use the [installation guide](phase4/INSTALL.md) for matching native binaries and wheels. Every adapter must receive a trusted policy and a small structured event. An adapter cannot protect a second unfiltered logger.

| Integration | Configuration and test |
| --- | --- |
| [Go](../integrations/go/README.md) | Serialized requests, cancellation and strict defaults |
| [Java and Spring Boot](../integrations/java/README.md) | Bounded CLI client and lifecycle-managed Spring bean |
| [Python OpenTelemetry](../integrations/opentelemetry/README.md) | Structured body and attribute projection |
| [Docker](../integrations/docker/README.md) | Scratch images with built-in presets |
| [GitHub Actions](../integrations/action/README.md) | Local JSON and NDJSON transformation |
| [VS Code](../extensions/vscode/README.md) | Private VSIX, virtual previews and exclusive output files |
| [Rust Tokio](runtime.md) | Compiled policies, reload and ordered backpressure |

## Express

```js
import { expressMiddleware } from "./adapters.mjs"
app.use(expressMiddleware(event => console.log(event)))
```

Register before request logging. Pass a small selection of request properties and omit URL query strings. Check error middleware separately.

## Fastify

```js
import Fastify from "fastify"
import { fastifyHook } from "./adapters.mjs"
const app = Fastify({ logger: false })
app.addHook("onRequest", fastifyHook(event => console.log(event)))
```

The hook runs before body parsing. Apply a second policy if you later construct application events. Avoid a parallel logger serializing the original request.

## NestJS

```js
import { RequestInterceptor } from "./adapters.mjs"
app.useGlobalInterceptors(new RequestInterceptor(event => console.log(event)))
```

The HTTP interceptor emits a small event and returns next.handle(). Guard failures, exception filters and startup output use separate paths. Review them independently.

## Pino and Winston

```js
import { pinoWriter, winstonWriter } from "./adapters.mjs"
const writePino = pinoWriter(process.stdout)
const writeWinston = winstonWriter(process.stdout)
for (const write of [writePino, writeWinston]) {
  try {
    write({ event: "login", token: "DEMO" })
  } catch {
    process.stderr.write("Event dropped\n")
  }
}
```

These examples keep log level and message outside the event and sanitize before formatting. Wrap every sink that would otherwise see the source. Handle asynchronous transport failures separately.

## Rust tracing

Run `cargo run -p logveil-core --example tracing`. The [example](../crates/logveil-core/examples/tracing.rs) sends only clean JSON into a tracing field. Do not put raw arguments in spans or automatic instrumentation.

## Python logging

[Install the local native wheel](python.md) and run `python examples/logging_example.py`. The existing logveil_local import works after installation. Prefer the typed API for new applications.

```python
import logging
from logveil_sdk import Redactor, log_event

logging.basicConfig(level=logging.INFO)
engine = Redactor(mode="strict", fields=["badge"])
log_event(logging.getLogger("orders"), {"badge": "DEMO", "id": 1}, redactor=engine)
```

Log only the processed message. Keep source data out of logger extras and exception metadata. [All ten standalone consumers](../examples/standalone/README.md) exercise real frameworks and assert the observed payloads.
