"""Time a local release CLI and sample process counters. Requires psutil."""

import json
import os
import subprocess
import tempfile
import time
from pathlib import Path
from statistics import median

import psutil

cli = (
    Path(os.getenv("CARGO_TARGET_DIR", "target"))
    / "release"
    / ("logveil.exe" if os.name == "nt" else "logveil")
)
sample = Path("benchmarks/flat.json").read_bytes().strip() + b"\n"
startup = []
for _ in range(21):
    start = time.perf_counter()
    subprocess.run([cli, "redact"], input=sample, check=True, stdout=subprocess.DEVNULL)
    startup.append(1000 * (time.perf_counter() - start))

print(json.dumps({"startup_one_record_ms_median": median(startup)}))
with tempfile.TemporaryDirectory(dir=cli.parent) as temp:
    source = Path(temp) / "source.ndjson"
    for count in (1000, 10000, 100000, 1000000):
        out = Path(temp) / f"out-{count}.ndjson"
        with source.open("wb") as stream:
            for _ in range(count // 1000):
                stream.write(sample * 1000)
        start = time.perf_counter()
        proc = psutil.Popen(
            [cli, "redact", source, "-o", out, "--stats"], stderr=subprocess.PIPE
        )
        rss = 0
        cpu = None
        while proc.poll() is None:
            try:
                memory = proc.memory_info()
                rss = max(rss, getattr(memory, "peak_wset", memory.rss))
                usage = proc.cpu_times()
                cpu = usage.user + usage.system
            except psutil.NoSuchProcess:
                break
            time.sleep(0.002)
        status = proc.wait()
        elapsed = time.perf_counter() - start
        assert status == 0 and proc.stderr.read().startswith(
            f"records={count} ".encode()
        )
        with out.open("rb") as stream:
            assert (
                sum(
                    1
                    for line in stream
                    if b"DEMO_PASSWORD" not in line and b"[REDACTED]" in line
                )
                == count
            )
        print(
            json.dumps(
                {
                    "records": count,
                    "seconds": round(elapsed, 5),
                    "records_s": round(count / elapsed),
                    "MB_s": round(count * len(sample) / elapsed / 1e6, 2),
                    "peak_bytes": rss,
                    "cpu_seconds": cpu,
                    "cpu_percent_one_core": round(cpu / elapsed * 100, 1)
                    if cpu
                    else None,
                }
            )
        )
