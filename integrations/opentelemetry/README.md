# Structured OpenTelemetry logs for Python

Use a local virtual environment and CPython 3.10+. From the checkout root, install the local project with `python -m pip install "./packages/python[otel]"` or install the supplied wheel and `opentelemetry-sdk>=1.46,<2`. This integration was tested with SDK 1.46.2. The release contains no registry package installation for LogVeil.

```sh
python integrations/opentelemetry/example.py
python -m unittest discover -s integrations/opentelemetry
```

[The example](example.py) wraps an in-memory exporter with `logveil_sdk.telemetry.RedactingExporter`. Supply a configured `Redactor` as the second argument or use the strict default. Put the wrapper directly before the trusted sink. A failed projection or a recursive synchronous export returns `LogRecordExportResult.FAILURE`. No retry of the original occurs. Exceptions from the sink are suppressed and failed flushes return false.

The exporter projects a dictionary or list body, or an absent body, and attributes into a structured event under `body` and `attributes`. Paths begin there. It omits exception-prefixed attributes, original resource, scope, trace context, severity text and event name. Numeric severity and timestamps are retained. Replacement scope is `logveil`. String messages and unsupported values reject the batch. Use JSON-compatible fields, at most 4,096 events and 16 MiB per batch. Unknown aliases and embedded free text can still pass.

Never attach another exporter to the raw processor chain. Raw data can still exist upstream, including in a batch processor queue. A context-local guard handles synchronous reentry. Keep transport logging isolated to avoid cross-thread feedback. LogVeil creates no network client. The downstream exporter and the application's own telemetry policy remain under your control.
