"""Supervise isolated clients, recording only numeric counters and memory samples."""

import argparse
import csv
import hashlib
import json
import os
import subprocess
import time
from pathlib import Path

import psutil

parser = argparse.ArgumentParser()
parser.add_argument("component", choices=["java", "go", "runtime"])
parser.add_argument("folder", type=Path)
parser.add_argument("--seconds", type=int, default=1800)
parser.add_argument("--bin-dir", type=Path, default=Path("target/phase4/stress"))
args = parser.parse_args()
binary = Path(os.environ["LOGVEIL_BIN"]).resolve(strict=True)
folder = args.bin_dir
suffix = ".exe" if os.name == "nt" else ""
jar = next(folder.glob("logveil-client-*.jar"))
cmd = {
    "runtime": [folder / ("sustain" + suffix)],
    "go": [folder / ("sustain-go" + suffix)],
    "java": [
        "java",
        "-Xms16m",
        "-Xmx128m",
        "-cp",
        str(folder) + os.pathsep + str(jar),
        "Sustain",
    ],
}[args.component]
args.folder.mkdir(parents=True, exist_ok=True)


def fingerprint(file):
    with open(file, "rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


with (args.folder / (args.component + ".csv")).open("x", newline="") as log:
    writer = csv.writer(log)
    writer.writerow(
        [
            "elapsed_ms",
            "records",
            "rotations",
            "p50_us",
            "p95_us",
            "p99_us",
            "parent_rss",
            "cli_rss",
            "cpu_s",
            "handles",
            "threads",
        ]
    )
    start = time.monotonic()
    proc = psutil.Popen(
        [*cmd, str(args.seconds)],
        stdout=subprocess.PIPE,
        stderr=subprocess.DEVNULL,
        text=True,
    )
    children = []
    elapsed = 0
    previous = 0
    try:
        while True:
            children = proc.children()
            if args.component == "runtime" or children:
                break
            if time.monotonic() - start > 15 or proc.poll() is not None:
                raise RuntimeError("startup failed")
            time.sleep(0.02)
        if args.component != "runtime" and (
            len(children) != 1 or Path(children[0].exe()).resolve() != binary
        ):
            raise RuntimeError("unexpected process tree")
        # Read in a separate time-bounded loop so a wedged child cannot strand the monitor.
        import queue
        import threading

        pending = queue.Queue()

        def consume():
            for line in proc.stdout:
                pending.put(line)
            pending.put(None)

        threading.Thread(target=consume, daemon=True).start()
        while (line := pending.get(timeout=45)) is not None:
            row = [int(x) for x in line.strip().split(",")]
            if len(row) != 6 or row[0] <= elapsed or row[1] <= previous:
                raise RuntimeError("stalled counter")
            elapsed, previous = row[:2]
            values = [""] * 5
            try:
                kids = proc.children()
                if kids != children:
                    if elapsed / 1000 < args.seconds - 1:
                        raise RuntimeError("worker changed")
                else:
                    tree = [proc, *kids]
                    usage = [p.cpu_times() for p in tree]
                    values = [
                        proc.memory_info().rss,
                        sum(p.memory_info().rss for p in kids),
                        round(sum(t.system + t.user for t in usage), 4),
                        sum(
                            p.num_handles() if os.name == "nt" else p.num_fds()
                            for p in tree
                        ),
                        sum(p.num_threads() for p in tree),
                    ]
            except psutil.NoSuchProcess:
                if elapsed / 1000 < args.seconds - 1:
                    raise
            writer.writerow(row + values)
            log.flush()
        if proc.wait(timeout=10) or elapsed < 1000 * args.seconds:
            raise RuntimeError("incomplete")
        if any(p.is_running() for p in children):
            raise RuntimeError("worker still running")
        meta = {
            "complete": True,
            "elapsed_ms": elapsed,
            "verified_records": previous,
            "worker_exit": True,
            "binary_sha256": fingerprint(jar if args.component == "java" else cmd[0]),
            "cli_sha256": fingerprint(binary),
        }
        (args.folder / (args.component + ".json")).write_text(
            json.dumps(meta, indent=2) + "\n"
        )
    finally:
        if proc.poll() is None:
            for p in children:
                if p.is_running():
                    p.kill()
            proc.kill()
            proc.wait(timeout=10)
