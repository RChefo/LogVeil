"""Explicit opt-in local filtering for OpenTelemetry structured log exports."""

from __future__ import annotations

from collections.abc import Iterator, Sequence
from contextlib import suppress
from contextvars import ContextVar
from typing import Any, cast

from opentelemetry.context import Context
from opentelemetry.logs import LogRecord
from opentelemetry.sdk.logs import ReadableLogRecord
from opentelemetry.sdk.logs.export import LogRecordExporter, LogRecordExportResult
from opentelemetry.sdk.resources import Resource
from opentelemetry.sdk.util.instrumentation import InstrumentationScope

from . import Redactor

_active: ContextVar[bool] = ContextVar("logveil_export", default=False)


class RedactingExporter(LogRecordExporter):
    """Wrap one trusted exporter. Only projected records reach it. No network client is created."""

    def __init__(
        self, downstream: LogRecordExporter, redactor: Redactor | None = None
    ) -> None:
        self._sink = downstream
        self._policy = redactor or Redactor()
        self._closed = False

    @staticmethod
    def _events(records: Sequence[ReadableLogRecord]) -> Iterator[dict[str, object]]:
        for item in records:
            record = item.log_record
            if not isinstance(record.body, (list, dict)) and record.body is not None:
                raise ValueError("Structured body required")
            attributes = {
                k: v
                for k, v in (record.attributes or {}).items()
                if not k.lower().startswith("exception.")
            }
            yield {"body": record.body, "attributes": attributes}

    def export(self, batch: Sequence[ReadableLogRecord]) -> LogRecordExportResult:
        if self._closed or _active.get():
            return LogRecordExportResult.FAILURE
        token = _active.set(True)
        try:
            with suppress(Exception):
                safe = self._policy.batch(self._events(batch))
                rebuilt = []
                for original, result in zip(batch, safe, strict=True):
                    data = cast(dict[str, Any], result)
                    attrs = data.get("attributes")
                    source = original.log_record
                    record = LogRecord(
                        timestamp=source.timestamp,
                        observed_timestamp=source.observed_timestamp,
                        context=Context(),
                        severity_number=source.severity_number,
                        body=data.get("body"),
                        attributes=attrs if isinstance(attrs, dict) else {},
                    )
                    rebuilt.append(
                        ReadableLogRecord(
                            log_record=record,
                            resource=Resource({}),
                            instrumentation_scope=InstrumentationScope("logveil"),
                        )
                    )
                if self._sink.export(rebuilt) == LogRecordExportResult.SUCCESS:
                    return LogRecordExportResult.SUCCESS
            return LogRecordExportResult.FAILURE
        finally:
            _active.reset(token)

    def force_flush(self, timeout_millis: int = 30000) -> bool:
        if self._closed or _active.get():
            return False
        token = _active.set(True)
        try:
            with suppress(Exception):
                return self._sink.force_flush(timeout_millis)
            return False
        finally:
            _active.reset(token)

    def shutdown(self, timeout_millis: float = 30000, **kwargs: Any) -> None:
        if not self._closed:
            self._closed = True
            with suppress(Exception):
                self._sink.shutdown(timeout_millis=timeout_millis, **kwargs)
