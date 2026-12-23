"""Compare object-to-object strict calls using the preserved rc.1 archive."""

import argparse
import importlib.util
import json
from math import ceil
from pathlib import Path
from statistics import median
from time import perf_counter_ns

from logveil_sdk import Redactor

parser = argparse.ArgumentParser()
parser.add_argument("old_module", type=Path)
parser.add_argument("old_cli", type=Path)
args = parser.parse_args()
spec = importlib.util.spec_from_file_location("original", args.old_module)
old = importlib.util.module_from_spec(spec)
spec.loader.exec_module(old)
compiled = Redactor(mode="strict")
old_cli = str(args.old_cli.resolve(strict=True))


def measure(label, f, count, width=1):
    for _ in range(10):
        f()
    rates = []
    latency = []
    for _ in range(5):
        start = perf_counter_ns()
        for _ in range(count):
            f()
        elapsed = perf_counter_ns() - start
        rates.append(round(count * width * 1e9 / elapsed))
    for _ in range(min(500, count)):
        start = perf_counter_ns()
        f()
        latency.append(perf_counter_ns() - start)
    latency.sort()
    print(
        json.dumps(
            {
                "case": case,
                "mode": label,
                "calls": count,
                "width": width,
                "records_s": rates,
                "median": median(rates),
                "p50_95_99_ns": [
                    latency[ceil(p * len(latency)) - 1] for p in (0.5, 0.95, 0.99)
                ],
            }
        ),
        flush=True,
    )


for case in ("flat", "nested"):
    raw = Path("benchmarks", case + ".json").read_text().strip()
    event = json.loads(raw)

    def before(event=event):
        return old.redact(event, old_cli)

    def after(event=event):
        return compiled.redact(event)

    assert before() == after() == json.loads(compiled.redact_json(raw))
    assert "DEMO" not in compiled.redact_json(raw)
    measure("cli-object", before, 500)
    measure("native-object", after, 500)
    measure("native-object-long", after, 50000)
    measure("native-json", lambda raw=raw: compiled.redact_json(raw), 50000)
    batch = [raw] * 128
    measure(
        "native-json-batch", lambda batch=batch: compiled.batch_json(batch), 500, 128
    )
