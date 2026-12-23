import unittest

from logveil_sdk import Redactor
from logveil_sdk.telemetry import RedactingExporter
from opentelemetry.sdk.logs import LoggerProvider
from opentelemetry.sdk.logs.export import (
    InMemoryLogRecordExporter,
    LogRecordExportResult,
    SimpleLogRecordProcessor,
)
from opentelemetry.sdk.resources import Resource


class TelemetryTest(unittest.TestCase):
    def test_local_projection(self):
        sink = InMemoryLogRecordExporter()
        exporter = RedactingExporter(sink, Redactor(fields=["badge"]))
        provider = LoggerProvider(
            resource=Resource({"service.name": "DEMO"}), shutdown_on_exit=False
        )
        provider.add_log_record_processor(SimpleLogRecordProcessor(exporter))
        logger = provider.get_logger("DEMO")
        body = {"token": "DEMO", "badge": 123, "city": "القاهرة"}
        logger.emit(
            body=body,
            attributes={"password": "DEMO", "ok": True, "exception.message": "DEMO"},
            severity_text="DEMO",
            event_name="DEMO",
        )
        (item,) = sink.get_finished_logs()
        self.assertEqual(
            item.log_record.body,
            {"token": "[REDACTED]", "badge": "[REDACTED]", "city": "القاهرة"},
        )
        self.assertEqual(
            dict(item.log_record.attributes), {"password": "[REDACTED]", "ok": True}
        )
        self.assertEqual(body["token"], "DEMO")
        self.assertNotIn("DEMO", item.to_json())
        logger.emit(body="DEMO")
        self.assertEqual(len(sink.get_finished_logs()), 1)
        self.assertTrue(exporter.force_flush())
        provider.shutdown()
        self.assertEqual(exporter.export([item]), LogRecordExportResult.FAILURE)

    def test_failed_or_recursive_sink_stays_closed(self):
        class Failing(InMemoryLogRecordExporter):
            def export(self, batch):
                self.nested = wrapped.export(batch)
                raise RuntimeError("DEMO")

        sink = Failing()
        wrapped = RedactingExporter(sink)
        self.assertEqual(wrapped.export([]), LogRecordExportResult.FAILURE)
        self.assertEqual(sink.nested, LogRecordExportResult.FAILURE)

    def test_batch_has_no_partial_export(self):
        source = InMemoryLogRecordExporter()
        provider = LoggerProvider(shutdown_on_exit=False)
        provider.add_log_record_processor(SimpleLogRecordProcessor(source))
        logger = provider.get_logger("test")
        logger.emit(body={"token": "DEMO"})
        logger.emit(body="DEMO")
        sink = InMemoryLogRecordExporter()
        result = RedactingExporter(sink).export(source.get_finished_logs())
        self.assertEqual(result, LogRecordExportResult.FAILURE)
        self.assertFalse(sink.get_finished_logs())
        provider.shutdown()
