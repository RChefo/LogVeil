"""Continuous Phase 2 batch workload. Flush only aggregate metrics to an exclusive file."""

import argparse
import hashlib
import json
import math
import sys
import time
from datetime import datetime, timezone
from pathlib import Path

import psutil
from logveil_sdk import RedactionError, Redactor, _native


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--seconds", type=int, default=7200)
    parser.add_argument(
        "--output", type=Path, default=Path("benchmarks/phase3/soak.jsonl")
    )
    args = parser.parse_args()
    if args.seconds < 1:
        parser.error("positive duration required")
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
            or stats.records != 128
            or stats.matched != 256
            or stats.changed != 256
            or stats.removed
        ):
            raise RuntimeError("Output or statistics mismatch")

    for _ in range(1000):
        step()
    args.output.parent.mkdir(exist_ok=True, parents=True)
    with args.output.open("x", encoding="utf8") as log:

        def emit(**values):
            log.write(
                json.dumps({"utc": datetime.now(timezone.utc).isoformat(), **values})
                + "\n"
            )
            log.flush()

        emit(
            start=True,
            seconds_requested=args.seconds,
            python=sys.version.split()[0],
            batch_size=128,
            native_sha256=hashlib.sha256(
                Path(_native.__file__).read_bytes()
            ).hexdigest(),
            rss=proc.memory_info().rss,
        )

        def cpu():
            t = proc.cpu_times()
            return t.user + t.system

        start = last = time.monotonic()
        last_cpu = cpu()
        count = checks = 0
        try:
            while last - start < args.seconds:
                end = min(start + args.seconds, last + 10)
                latencies = []
                interval = 0
                while time.monotonic() < end:
                    t = time.perf_counter_ns()
                    step()
                    if interval % 32 == 0:
                        latencies.append(time.perf_counter_ns() - t)
                    interval += 1
                    count += 128
                    if interval % 1024 == 0:
                        try:
                            engine.redact_json('{"token":"DEMO"')
                        except RedactionError as err:
                            if "DEMO" in str(err) or err.__context__ is not None:
                                raise RuntimeError("Unsafe rejection") from None
                            checks += 1
                        else:
                            raise RuntimeError("Invalid input accepted")
                if not latencies:
                    break
                now = time.monotonic()
                usage = cpu()
                latencies.sort()
                mem = proc.memory_info()
                handles = (
                    proc.num_handles()
                    if hasattr(proc, "num_handles")
                    else proc.num_fds()
                )
                emit(
                    elapsed=round(now - start, 5),
                    interval=round(now - last, 5),
                    records=count,
                    records_s=round(interval * 128 / (now - last)),
                    cpu_pct=round(100 * (usage - last_cpu) / (now - last), 2),
                    cpu_s=round(usage, 3),
                    rss=mem.rss,
                    peak_bytes=getattr(mem, "peak_wset", None),
                    threads=proc.num_threads(),
                    handles=handles,
                    samples=len(latencies),
                    batch_ns=[
                        latencies[math.ceil(len(latencies) * p) - 1]
                        for p in (0.5, 0.95, 0.99)
                    ],
                    rejections=checks,
                    errors=0,
                )
                last, last_cpu = now, usage
        except Exception:
            emit(
                complete=False,
                elapsed=time.monotonic() - start,
                records=count,
                errors=1,
            )
            return 1
        elapsed = time.monotonic() - start
        emit(
            complete=elapsed >= args.seconds,
            elapsed=elapsed,
            records=count,
            rejections=checks,
            errors=0,
        )
        return int(elapsed < args.seconds)


if __name__ == "__main__":
    sys.exit(main())
