"""Pair process startup and whole-file runs on one machine. All file data is synthetic."""

import argparse
import json
import subprocess
import tempfile
import time
from pathlib import Path

import psutil

parser = argparse.ArgumentParser()
parser.add_argument("before", type=Path)
parser.add_argument("after", type=Path)
parser.add_argument("--variant", type=Path)
parser.add_argument("--label", default="buffer16")
phases = parser.add_mutually_exclusive_group()
phases.add_argument("--phase4", action="store_true")
phases.add_argument("--phase5", action="store_true")
args = parser.parse_args()
programs = {"phase2": args.before.resolve(), "rc2": args.after.resolve()}
if args.phase4:
    programs = {"rc2": args.before.resolve(), "rc3": args.after.resolve()}
if args.phase5:
    programs = {"rc3": args.before.resolve(), "rc4": args.after.resolve()}
if args.variant:
    programs[args.label] = args.variant.resolve()
proc = psutil.Process()
if hasattr(proc, "cpu_affinity"):
    cpus = proc.cpu_affinity()
    proc.cpu_affinity([cpus[min(4, len(cpus) - 1)]])
row = Path("benchmarks/flat.json").read_bytes().strip() + b"\n"
expected = subprocess.check_output([args.before, "redact"], input=row, timeout=15)
if not expected or b"DEMO" in expected:
    raise RuntimeError("fixture failed")
for repeat in range(31):
    for key, exe in list(programs.items())[:: 1 if repeat % 2 == 0 else -1]:
        start = time.perf_counter_ns()
        safe = subprocess.check_output([exe, "redact"], input=row, timeout=15)
        elapsed = time.perf_counter_ns() - start
        assert safe == expected
        print(json.dumps({"version": key, "startup_ns": elapsed}))
with tempfile.TemporaryDirectory() as folder:
    source = Path(folder) / "input.ndjson"
    with source.open("wb") as stream:
        for _ in range(1000):
            stream.write(row * 1000)
    for repeat in range(7):
        for key, exe in list(programs.items())[:: 1 if repeat % 2 == 0 else -1]:
            dest = Path(folder) / f"clean-{repeat}-{key}.ndjson"
            peak = 0
            start = time.perf_counter()
            job = psutil.Popen([exe, "redact", source, "-o", dest])
            cpu = 0
            while job.poll() is None:
                if time.perf_counter() - start > 90:
                    job.kill()
                    job.wait(timeout=10)
                    raise RuntimeError("file benchmark timed out")
                try:
                    mem = job.memory_info()
                    peak = max(peak, getattr(mem, "peak_wset", mem.rss))
                    used = job.cpu_times()
                    cpu = used.system + used.user
                except psutil.NoSuchProcess:
                    break
                time.sleep(0.002)
            elapsed = time.perf_counter() - start
            if job.wait(timeout=10):
                raise RuntimeError("CLI failure")
            with dest.open("rb") as stream:
                for _ in range(1000):
                    if stream.read(len(expected) * 1000) != expected * 1000:
                        raise RuntimeError("output mismatch")
                if stream.read(1):
                    raise RuntimeError("unexpected output")
            dest.unlink()
            print(
                json.dumps(
                    {
                        "version": key,
                        "seconds": elapsed,
                        "peak_bytes": peak,
                        "records_s": round(1000000 / elapsed),
                        "cpu_pct": round(100 * cpu / elapsed, 1),
                    }
                ),
                flush=True,
            )
