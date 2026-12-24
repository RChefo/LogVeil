"""Alternate two release binaries. Run after builds finish. Requires psutil."""

import argparse
import csv
import os
import subprocess
import time
from pathlib import Path
from statistics import mean, median, stdev, variance

import psutil

parser = argparse.ArgumentParser()
parser.add_argument("--diagnose", action="store_true")
parser.add_argument("--runs", type=int, default=9)
phases = parser.add_mutually_exclusive_group()
phases.add_argument("--phase3", action="store_true")
phases.add_argument("--phase4", action="store_true")
phases.add_argument("--phase5", action="store_true")
parser.add_argument("--folder", type=Path)
args = parser.parse_args()
phase = next((p for p in ("phase5", "phase4", "phase3") if getattr(args, p)), "phase2")
out = args.folder or Path("benchmarks") / phase
out.mkdir(exist_ok=True)
exe = "logveil-probe" + (".exe" if os.name == "nt" else "")
host = psutil.Process()
available = host.cpu_affinity() if hasattr(host, "cpu_affinity") else []
chosen = [available[min(len(available) - 1, 4)]] if available else []
columns = [
    "version",
    "case",
    "records",
    "warm",
    "workers",
    "pinned",
    "repetition",
    "rss_B",
    "records_s",
    "MB_s",
    "cpu_pct",
    "mean_ns",
    "p50_ns",
    "p95_ns",
    "p99_ns",
]


def run(build, case, count, warm, workers, pin, alloc=False):
    folder = phase + "-" + build + ("-alloc" if alloc else "")
    path = Path("target") / folder / "release" / exe
    if chosen:
        host.cpu_affinity(chosen if pin else available)
    try:
        child = psutil.Popen(
            [path, case, str(count), str(warm), str(workers)],
            stdout=subprocess.PIPE,
            text=True,
        )
        peak = 0
        deadline = time.monotonic() + 60
        while child.poll() is None:
            if time.monotonic() >= deadline:
                child.kill()
                child.wait(timeout=10)
                raise TimeoutError("Probe exceeded its execution deadline")
            try:
                m = child.memory_info()
                peak = max(peak, getattr(m, "peak_wset", m.rss))
            except psutil.NoSuchProcess:
                break
            time.sleep(0.005)
        line = child.stdout.read().strip()
        if child.wait():
            raise RuntimeError("probe failed")
        return peak, line.split(",")
    finally:
        if chosen:
            host.cpu_affinity(available)


rows = []


def compare(case, n, warm, workers, pin, count, file):
    groups = {}
    for i in range(count):
        versions = (
            ["before"]
            if args.diagnose
            else ["before", "after"][:: 1 if i % 2 == 0 else -1]
        )
        for tag in versions:
            peak, values = run(tag, case, n, warm, workers, pin)
            row = [
                tag,
                case,
                n,
                warm,
                workers,
                int(pin and bool(chosen)),
                i + 1,
                peak,
                *values,
            ]
            rows.append(row)
            file.writerow(row)
            groups.setdefault(tag, []).append(int(values[0]))
    for tag, rates in groups.items():
        print(
            tag,
            case,
            n,
            warm,
            workers,
            pin,
            round(median(rates)),
            round(variance(rates)),
            round(100 * stdev(rates) / mean(rates), 2),
            flush=True,
        )


with (out / ("diagnostic.csv" if args.diagnose else "throughput.csv")).open(
    "w", newline=""
) as fp:
    file = csv.writer(fp)
    file.writerow(columns)
    if args.diagnose:
        for pin, warm in [(False, 0), (False, 5000), (True, 5000), (True, 100000)]:
            compare("flat", 200000, warm, 1, pin, 7, file)
    else:
        for case in ["flat", "nested"]:
            compare(case, 1000000, 50000, 1, True, args.runs, file)
            fp.flush()
        for workers in (1, 2, 4, 8, 16):
            compare("flat", 500000, 10000, workers, False, 3, file)
if not args.diagnose:
    with (out / "allocations.csv").open("w", newline="") as fp:
        file = csv.writer(fp)
        file.writerow(
            [
                "version",
                "case",
                "records",
                "allocs",
                "reallocs",
                "bytes_allocated",
                "bytes_reallocated",
            ]
        )
        for case in ["flat", "nested"]:
            for build in ["before", "after"]:
                _, values = run(build, case, 10000, 5000, 1, True, True)
                file.writerow([build, case, 10000, *values])
