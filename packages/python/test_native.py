import io
import json
import logging
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from unittest.mock import patch

from logveil_sdk import ConfigurationError, RedactionError, Redactor, Stats, log_event

ROOT = Path(__file__).resolve().parents[2]


class NativeSDK(unittest.TestCase):
    def test_shared_policy_vectors(self):
        with patch(
            "subprocess.run", side_effect=AssertionError("unexpected subprocess")
        ):
            for case in json.loads(
                (ROOT / "tests/cases.json").read_text(encoding="utf8")
            ):
                engine = Redactor.from_config({"redaction": case["options"]})
                event = case["input"]
                result = engine(event)
                self.assertEqual(result, case["output"])
                self.assertEqual(engine(result), result)
                self.assertEqual(engine.batch([event, event]), [result, result])
                text, counts = engine.report(json.dumps(event))
                self.assertEqual(json.loads(text), result)
                self.assertEqual(counts.output_bytes, len(text.encode()))
                self.assertNotIn("DEMO", repr(counts))

    def test_strict_toml_and_ndjson(self):
        engine = Redactor.from_config(
            (ROOT / "examples/logveil.toml").read_bytes(), format="toml"
        )
        output = io.BytesIO()
        stats = engine.ndjson(
            io.BytesIO((ROOT / "examples/events.ndjson").read_bytes()), output
        )
        self.assertNotIn(b"DEMO", output.getvalue())
        self.assertEqual((stats.records, stats.matched, stats.removed), (3, 6, 1))
        self.assertIn("مستخدم", output.getvalue().decode())
        self.assertEqual(
            Redactor().redact_json('{"email":"demo@example.invalid"}'),
            '{"email":"[REDACTED]"}',
        )

    def test_lazy_and_bounded(self):
        seen = []

        def events():
            for i in range(10):
                seen.append(i)
                yield {"token": i}

        engine = Redactor()
        stream = engine.stream(events())
        self.assertEqual(next(stream), {"token": "[REDACTED]"})
        self.assertEqual(seen, [0])
        seen.clear()
        with self.assertRaises(RedactionError):
            engine.batch(events(), max_records=2)
        self.assertEqual(seen, [0, 1, 2])
        with self.assertRaises(RedactionError):
            engine.batch_json(['{"token":1}'], max_bytes=12)
        self.assertEqual(engine.batch_json([]), ([], Stats(0, 0, 0, 0, 0, 0)))

    def test_stream_failure_and_short_writes(self):
        class Sink(io.BytesIO):
            def write(self, data):
                return super().write(data[:3])

        sink = Sink()
        with self.assertRaisesRegex(RedactionError, "^Stream failed at line 3$"):
            Redactor().ndjson(
                io.BytesIO(b'\r\n{"token":"DEMO"}\r\n{"DEMO":\n{}\n'), sink
            )
        self.assertEqual(sink.getvalue(), b'{"token":"[REDACTED]"}\n')
        with self.assertRaises(RedactionError):
            Redactor(max_record_size=2).ndjson(io.BytesIO(b"   \n"), sink)
        self.assertEqual(
            Redactor(max_record_size=2).ndjson(io.BytesIO(b"{}\r\n"), sink).records, 1
        )

    def test_rejections_are_sanitized(self):
        for config in [
            '{"DEMO":[]}',
            '{"limits":[]}',
            '{"privacy":{"telemetry":true}}',
            '{"redaction":{"mode":"custom"}}',
        ]:
            with self.assertRaises(ConfigurationError) as problem:
                Redactor.from_config(config)
            self.assertNotIn("DEMO", str(problem.exception))
            self.assertIsNone(problem.exception.__context__)
        for text in [b'{"k":1,"k":"DEMO"}', b'{"x":"\xff"}', b'{"DEMO":']:
            with self.assertRaises(RedactionError) as problem:
                Redactor().redact_json(text)
            self.assertIsNone(problem.exception.__context__)
            self.assertNotIn("DEMO", repr(problem.exception))
        invalid = io.StringIO()
        logger = logging.getLogger("logveil.tests.dropped")
        self.addCleanup(setattr, logger, "propagate", logger.propagate)
        logger.propagate = False
        self.addCleanup(logger.handlers.clear)
        logger.addHandler(logging.StreamHandler(invalid))
        self.assertFalse(log_event(logger, {"DEMO": object()}))
        self.assertEqual(invalid.getvalue(), "Event dropped\n")

    def test_shared_native_engine(self):
        engine = Redactor()
        events = [json.dumps({"index": i, "token": "DEMO"}) for i in range(1200)]
        with ThreadPoolExecutor(max_workers=8) as pool:
            results = list(pool.map(engine.redact_json, events))
        self.assertTrue(
            all(
                json.loads(text) == {"index": i, "token": "[REDACTED]"}
                for i, text in enumerate(results)
            )
        )

    def test_iterator_error_is_private(self):
        class Broken:
            def __iter__(self):
                raise RuntimeError("DEMO")

        with self.assertRaisesRegex(RedactionError, "^Batch rejected$") as problem:
            Redactor().batch(Broken())
        self.assertIsNone(problem.exception.__context__)

    def test_document_and_object_boundaries(self):
        with self.assertRaises(ConfigurationError):
            Redactor(fields="DEMO")
        with self.assertRaises(ConfigurationError):
            Redactor.from_config({}, format="toml")
        with self.assertRaises(ConfigurationError):
            Redactor.from_config("{}", format="yaml")
        with self.assertRaises(ConfigurationError):
            Redactor(
                rules=[
                    {
                        "field": "DEMO",
                        "action": {"type": "mask", "keep_start": 200, "keep_end": 0},
                    }
                ]
            )
        for action in [
            lambda r: r.report(7),
            lambda r: r.batch_json([], max_bytes=0),
            lambda r: r.batch_json(["{}"], max_bytes=1),
            lambda r: next(r.stream([None])),
        ]:
            with self.assertRaises(RedactionError) as problem:
                action(Redactor())
            self.assertIsNone(problem.exception.__context__)
        self.assertEqual(
            list(Redactor().stream([{"token": 0}])), [{"token": "[REDACTED]"}]
        )

        class NoProgress(io.BytesIO):
            def write(self, data):
                return 0

        with self.assertRaisesRegex(RedactionError, "Stream failed at line 1"):
            Redactor().ndjson(io.BytesIO(b'{"token":"DEMO"}'), NoProgress())


class PolicyLimits(unittest.TestCase):
    def test_compilation_caps_untrusted_iterables(self):
        counts = []

        def fields():
            for index in range(1000):
                counts.append(index)
                yield f"test{index}"

        with self.assertRaises(ConfigurationError):
            Redactor(fields=fields())
        self.assertEqual(len(counts), 257)
        counts.clear()
        with self.assertRaises(ConfigurationError):
            Redactor(
                fields=["token"] * 255,
                rules=(
                    {"field": key, "action": {"type": "redact"}} for key in fields()
                ),
            )
        self.assertEqual(len(counts), 2)
