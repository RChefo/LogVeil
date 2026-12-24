# LogVeil for Python

Local, Rust-backed field redaction for structured events. This release candidate is for evaluation. Install a verified local wheel in an isolated Python 3.10+ environment. See the [source build and API guide](https://github.com/RChefo/LogVeil/blob/main/docs/python.md).

```python
from logveil_sdk import Redactor

redactor = Redactor(mode="strict")
assert redactor.redact({"token": "DEMO"}) == {"token": "[REDACTED]"}
```

Unknown fields, free text and object keys may contain sensitive data. Drop failed records and never log raw inputs as a fallback. Use synthetic data for evaluation. LogVeil is available under MIT OR Apache-2.0. See the included license and dependency notices.
