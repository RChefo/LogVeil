"""Sample an isolated consumer without modifying its Tokio configuration."""

import argparse
import csv
import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

import psutil

parser = argparse.ArgumentParser()
parser.add_argument("exe", type=Path)
parser.add_argument("out", type=Path)
parser.add_argument("--seconds", type=int, default=600)
args = parser.parse_args()
env = os.environ.copy()
env.pop("TOKIO_WORKER_THREADS", None)
exe = args.exe.resolve(strict=True)
start = time.monotonic()
peak = 0
status = "incomplete"
with tempfile.TemporaryDirectory() as cwd, tempfile.TemporaryFile(mode="w+b") as output:
    proc = psutil.Popen(
        [exe, str(args.seconds)],
        cwd=cwd,
        env=env,
        stdout=output,
        stderr=subprocess.DEVNULL,
    )
    try:
        with args.out.with_suffix(".csv").open("x", newline="") as log:
            csvout = csv.writer(log)
            csvout.writerow(["elapsed_s", "threads", "rss_bytes", "cpu_s", "handles"])
            while proc.poll() is None:
                try:
                    elapsed = time.monotonic() - start
                    threads = proc.num_threads()
                    peak = max(peak, threads)
                    cpu = proc.cpu_times()
                    csvout.writerow(
                        [
                            round(elapsed, 3),
                            threads,
                            proc.memory_info().rss,
                            round(cpu.user + cpu.system, 3),
                            proc.num_handles() if os.name == "nt" else proc.num_fds(),
                        ]
                    )
                    log.flush()
                    if threads > 128 or elapsed > args.seconds + 30:
                        status = "safety stop"
                        break
                except psutil.NoSuchProcess:
                    break
                time.sleep(1)
        if proc.poll() is None:
            proc.kill()
        if proc.wait(timeout=10) == 0:
            status = "exited"
    finally:
        if proc.poll() is None:
            proc.kill()
            proc.wait(timeout=10)
    output.seek(0)
    rows = [[int(x) for x in row.split(b",")] for row in output.read().splitlines()]
    if any(
        len(row) != 6 or (i and row[1] <= rows[i - 1][1]) for i, row in enumerate(rows)
    ):
        raise RuntimeError("Invalid measurement")
    if status == "exited" and rows and rows[-1][0] >= args.seconds * 1000:
        status = "passed"
    with args.out.with_suffix(".json").open("x") as file:
        json.dump(
            {
                "status": status,
                "peak_threads": peak,
                "seconds": args.seconds,
                "columns": [
                    "elapsed_ms",
                    "records",
                    "rotations",
                    "p50_us",
                    "p95_us",
                    "p99_us",
                ],
                "windows": rows,
            },
            file,
            indent=2,
        )
        file.write("\n")
    print(status, peak, rows[-1][:3] if rows else [], flush=True)
    if status != "passed":
        raise SystemExit(1)
