"""Exercise a single Python/Rust engine repeatedly without retaining results."""

import argparse
import json
import time
from pathlib import Path

import psutil
from logveil_sdk import RedactionError, Redactor

parser = argparse.ArgumentParser()
parser.add_argument("--seconds", type=int, default=120)
args = parser.parse_args()
if args.seconds < 10:
    parser.error("Use at least ten seconds")

proc = psutil.Process()
engine = Redactor()
batch = []
expected = []
for i in range(128):
    payload = {
        "id": i,
        "name": "اختبار" * (i % 20),
        "token": "DEMO",
        "user": [{"email": "x@example.invalid"}],
    }
    batch.append(json.dumps(payload, ensure_ascii=False))
    expected.append(
        json.dumps(
            {**payload, "token": "[REDACTED]", "user": [{"email": "[REDACTED]"}]},
            ensure_ascii=False,
            separators=(",", ":"),
        )
    )


def step():
    output, stats = engine.batch_json(batch)
    if (
        output != expected
        or stats.records != len(batch)
        or stats.changed != len(batch) * 2
    ):
        raise RuntimeError("Unexpected output or counters")


for _ in range(1000):
    step()
start = time.perf_counter()
count = 0
with Path("benchmarks/phase2/stability.jsonl").open("w") as log:
    for second in range(args.seconds + 1):
        while (now := time.perf_counter() - start) < second:
            step()
            count += len(batch)
        try:
            engine.redact_json('{"token":"DEMO"')
        except RedactionError as err:
            if "DEMO" in str(err):
                raise RuntimeError("Unsafe error") from None
        else:
            raise RuntimeError("Invalid event accepted")
        log.write(
            json.dumps(
                {
                    "seconds": round(now, 5),
                    "records": count,
                    "rss_B": proc.memory_info().rss,
                    "errors_checked": second + 1,
                }
            )
            + "\n"
        )
        log.flush()
print(count, "records verified")
