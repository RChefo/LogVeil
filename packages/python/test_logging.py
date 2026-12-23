import io
import json
import logging
import unittest

from logveil_local import RedactionError, log_event, redact


class LocalLogging(unittest.TestCase):
    def test_clean_and_unchanged(self):
        original = {"nested": [{"password": "DEMO"}], "name": "اختبار"}
        result = redact(original)
        self.assertEqual(result["nested"][0]["password"], "[REDACTED]")
        self.assertEqual(result["name"], original["name"])
        self.assertEqual(original["nested"][0]["password"], "DEMO")

    def test_sink(self):
        output = io.StringIO()
        logger = logging.getLogger("logveil.tests.sink")
        self.addCleanup(setattr, logger, "propagate", logger.propagate)
        self.addCleanup(logger.setLevel, logger.level)
        logger.setLevel(logging.INFO)
        logger.propagate = False
        self.addCleanup(logger.handlers.clear)
        logger.addHandler(logging.StreamHandler(output))
        self.assertTrue(log_event(logger, {"token": "DEMO"}))
        self.assertEqual(json.loads(output.getvalue()), {"token": "[REDACTED]"})
        self.assertFalse(
            log_event(logger, {"token": "DEMO"}, "not-a-logveil-executable")
        )
        self.assertFalse(log_event(logger, "DEMO"))
        self.assertNotIn("DEMO", output.getvalue())

    def test_exception(self):
        class Broken(dict):
            def items(self):
                raise RuntimeError("DEMO")

        for invalid in [
            Broken(token="DEMO"),
            "DEMO",
            {"token": float("inf")},
            {"secret": object()},
        ]:
            with self.assertRaisesRegex(RedactionError, "^Event rejected$"):
                redact(invalid)

    def test_reentrant_sink_stops_and_resets(self):
        calls = []
        logger = logging.getLogger("logveil.tests.reentrant")

        class Reentrant(logging.Handler):
            def emit(self, record):
                calls.append(record.getMessage())
                log_event(logger, {"password": "DEMO"}, level=logging.WARNING)
                raise RuntimeError("DEMO")

        handler = Reentrant()
        logger.addHandler(handler)
        self.addCleanup(logger.removeHandler, handler)
        self.assertFalse(log_event(logger, {"password": "DEMO"}, level=logging.WARNING))
        self.assertEqual(calls, ['{"password":"[REDACTED]"}'])
        self.assertFalse(log_event(logger, object()))
        self.assertEqual(calls[-1], "Event dropped")
        self.assertEqual(len(calls), 2)
