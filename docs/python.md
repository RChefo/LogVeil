# Native Python SDK

Local evaluation only. Do not install a similarly named package from a public registry. Use a trusted copy of this repository. The distribution metadata is `logveil-sdk 0.1.0rc4` for private wheel testing. There is no official registry distribution.

## Build and install

Use a regular CPython interpreter, Rust with a native linker and pip. The wheel targets the CPython 3.10+ stable ABI. Local runtime verification used CPython 3.14.3 on Windows x64 and CPython 3.13 on Linux x64 under WSL and Linux ARM64 under QEMU. See the [hosted verification record](phase5/REVIEW.md) for native runner results. Run from the repository root.

```sh
python -m venv .venv
```

Activate with `.venv\Scripts\Activate.ps1` on PowerShell or `. .venv/bin/activate` on POSIX. From an activated environment run the following. Building can fetch the maturin build backend and Rust dependencies. Installation uses only the resulting wheel. Use a fresh target/wheels directory per build platform. These commands produce a development wheel. Keep it local because native debug strings and Cargo metadata can contain build paths. For archive validation, follow the [release checks](release.md) including path remapping, target-specific notices and `scripts/prepare_wheel.py`.

```sh
python -m pip wheel ./packages/python --wheel-dir target/wheels --no-deps
python -c "from pathlib import Path; import subprocess,sys; wheel, = Path('target/wheels').glob('logveil_sdk-*.whl'); subprocess.run([sys.executable,'-m','pip','install','--no-index','--force-reinstall',wheel],check=True)"
python -m unittest discover -s packages/python
python examples/logging_example.py
```

For direct source installation in a fresh environment use `python -m pip install ./packages/python`. On Windows x64 the wheel built from the [project manifest](../packages/python/pyproject.toml) is `target/wheels/logveil_sdk-0.1.0rc4-cp310-abi3-win_amd64.whl`. The native module is private. Public types ship with py.typed. Development checks use `python -m pip install mypy` and `python -m mypy --strict packages/python/src`.

## One compiled policy

```python
from io import BytesIO
from pathlib import Path
from logveil_sdk import Redactor, RedactionError, ConfigurationError

try:
    engine = Redactor.from_config(Path("examples/logveil.toml").read_bytes(), format="toml")
    text, stats = engine.report('{"token":"DEMO"}')
    assert stats.changed == 1
    assert "DEMO" not in text
    clean, totals = engine.batch_json([b'{"token": 1}', '{"password":"DEMO"}'])
    assert totals.records == 2
    assert list(engine.stream([{"token": "DEMO"}])) == [{"token": "[REDACTED]"}]
    sink = BytesIO()
    counts = engine.ndjson(BytesIO(b'{"token":1}\n'), sink)
    assert counts.records == 1
except ConfigurationError:
    raise SystemExit("Policy rejected")
except RedactionError:
    raise SystemExit("Event dropped")
```

| API | Contract |
| --- | --- |
| `Redactor(mode="strict", fields=(), rules=(), replacement="[REDACTED]", max_depth=64, max_record_size=1048576)` | Keyword settings. Compile once and reuse, including across threads. |
| `Redactor.from_config(data, format="json")` | File envelope as UTF-8 bytes, text or a JSON mapping. Accepts TOML text or bytes with the format argument. A missing profile in a document uses standard. |
| `engine(event)` or `engine.redact(event)` | New JSON object or list. Use plain JSON values and string keys. Python serialization occurs before Rust checks the encoded byte limit. Avoid custom objects. |
| `engine.redact_json(raw)` and `engine.report(raw)` | Accept bytes or text. Return compact text or a pair of text and immutable Stats. Avoids rebuilding the input object in Python. |
| `engine.batch(events)` and `engine.batch_json(records)` | Return a list of fresh events or a pair of compact strings list and aggregate Stats. Keyword bounds max_records and max_bytes use the [shared batch semantics](api.md#reuse-streams-and-batches). The whole batch must pass. |
| `engine.stream(events)` | Lazy iterator of processed events. Stop pulling to apply backpressure. |
| `engine.ndjson(source, destination)` | Binary file-like streams. Bounded reads, short-write handling, stop on first error, flush on completion. Prior processed output may remain. |
| `log_event(logger, event, redactor=engine, level=logging.INFO)` | Emit processed JSON or a fixed warning. Returns success as a boolean. Configure handlers separately. |

Stats contains only records, input_bytes, output_bytes, matched, changed and removed. Errors are fixed messages with an optional line number. Never log the source or tracebacks with locals. ConfigurationError is a RedactionError subtype. The original `logveil_local` import remains available after installation. An explicit executable argument is rejected. LOGVEIL_BIN is ignored. There is no subprocess fallback. The logging example, [configuration semantics](api.md) and [shared tests](../packages/python/test_native.py) are part of the checkout.
