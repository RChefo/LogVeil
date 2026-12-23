"""Local safety-checked measurements. Run with the native Python otel extra and built action."""

import json
import os
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

from logveil_sdk import Redactor
from logveil_sdk.telemetry import RedactingExporter
from opentelemetry.sdk.logs import LoggerProvider
from opentelemetry.sdk.logs.export import (
    InMemoryLogRecordExporter,
    LogRecordExportResult,
    SimpleLogRecordProcessor,
)


def measure(label, count, call):
    call()
    samples = []
    for _ in range(5):
        start = time.perf_counter_ns()
        call()
        samples.append(time.perf_counter_ns() - start)
    print(
        json.dumps(
            {
                "label": label,
                "records": count,
                "elapsed_ns": samples,
                "median_records_s": round(count * 1e9 / statistics.median(samples)),
            }
        ),
        flush=True,
    )


raw = Path("benchmarks/flat.json").read_text().strip()
redact = Redactor(mode="strict")
expected = redact.redact_json(raw)
assert "DEMO" not in expected
event = json.loads(raw)
provider = LoggerProvider(shutdown_on_exit=False)
staging = InMemoryLogRecordExporter()
provider.add_log_record_processor(SimpleLogRecordProcessor(staging))
logger = provider.get_logger("demo")
for _ in range(128):
    logger.emit(body=event)
batch = staging.get_finished_logs()
assert len(batch) == 128
sink = InMemoryLogRecordExporter()
exporter = RedactingExporter(sink, redact)


def export():
    for _ in range(100):
        assert exporter.export(batch) == LogRecordExportResult.SUCCESS
        results = sink.get_finished_logs()
        assert len(results) == 128 and all(
            r.log_record.body == json.loads(expected) for r in results
        )
        sink.clear()


measure("otel-filter-and-check", 12800, export)
exporter.shutdown()
provider.shutdown()


def native():
    for _ in range(100):
        rows, stats = redact.batch_json([raw] * 128)
        assert stats.records == 128 and rows == [expected] * 128


measure("python-native-batch-and-check", 12800, native)
with tempfile.TemporaryDirectory() as w:
    folder = Path(w)
    (folder / "in").write_bytes((raw.encode() + b"\n") * 10000)
    action = Path("integrations/action/run.mjs").resolve()
    env = dict(
        os.environ,
        GITHUB_WORKSPACE=w,
        GITHUB_OUTPUT=str(folder / "stats"),
        LOGVEIL_INPUT="in",
        LOGVEIL_OUTPUT="out",
    )

    def check_action():
        subprocess.run(
            ["node", action], cwd=folder, env=env, capture_output=True, check=True
        )
        assert (folder / "out").read_bytes() == (expected.encode() + b"\n") * 10000
        (folder / "out").unlink()

    measure("action-launch-file-and-check", 10000, check_action)
