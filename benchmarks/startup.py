"""Measure the same Windows Python launch with and without console inheritance."""

import argparse
import csv
import itertools
import statistics
import subprocess
import time
from collections import defaultdict
from pathlib import Path

import psutil

parser = argparse.ArgumentParser()
parser.add_argument("before", type=Path)
parser.add_argument("after", type=Path)
parser.add_argument("output", type=Path)
args = parser.parse_args()
programs = {"phase2": args.before.resolve(), "rc2": args.after.resolve()}
proc = psutil.Process()
cpus = proc.cpu_affinity()
proc.cpu_affinity([cpus[min(4, len(cpus) - 1)]])
row = Path("benchmarks/flat.json").read_bytes().strip() + b"\n"
expected = (
    b'{"service":"checkout","status":200,"email":"d***@example.invalid",'
    b'"password":"[REDACTED]","request_id":"req-0042","elapsed_ms":12}'
)
data = defaultdict(list)
modes = {"inherit": 0, "no_console": subprocess.CREATE_NO_WINDOW}
cases = list(itertools.product(programs, modes, ["--version", "redact"]))
with args.output.open("x", newline="") as out:
    writer = csv.writer(out)
    writer.writerow(["round", "build", "console", "command", "elapsed_ns"])
    for i in range(32):
        # Rotate and reverse the order to distribute early and late positions.
        offset = (i // 2) % len(cases)
        order = cases[offset:] + cases[:offset]
        if i % 2:
            order.reverse()
        for build, mode, cmd in order:
            payload = row if cmd == "redact" else b""
            start = time.perf_counter_ns()
            try:
                answer = subprocess.check_output(
                    [programs[build], cmd],
                    input=payload,
                    creationflags=modes[mode],
                    timeout=5,
                )
            except subprocess.TimeoutExpired:
                writer.writerow([i, build, mode, cmd, "timeout"])
                out.flush()
                raise
            duration = time.perf_counter_ns() - start
            answer = answer.strip()
            if cmd == "redact":
                assert answer == expected
            else:
                assert answer.startswith(b"logveil 0.1.0-rc.")
            if i:
                writer.writerow([i, build, mode, cmd, duration])
                out.flush()
                data[build, mode, cmd].append(duration)
for key, values in data.items():
    print(*key, f"median {statistics.median(values) / 1e6:.3f} ms")
