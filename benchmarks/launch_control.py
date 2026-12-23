"""Time process creation, entry to a disposable instrumented CLI and shutdown."""

import argparse
import csv
import os
import shutil
import subprocess
import time
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument(
    "source", type=Path, help="Extracted trusted source, never the working tree"
)
parser.add_argument("original", type=Path)
parser.add_argument("clean", type=Path)
parser.add_argument("output", type=Path)
parser.add_argument("--rounds", type=int, default=15)
args = parser.parse_args()
suffix = ".exe" if os.name == "nt" else ""
source = args.source.resolve()
if source == Path.cwd() or not source.is_relative_to(Path(".local").resolve()):
    raise SystemExit("Use a disposable extraction under .local")
build = source.parent / ("timing-" + source.name)
build.mkdir()
shutil.copytree(
    source / "crates", build / "crates", ignore=shutil.ignore_patterns("target")
)
for name in ("Cargo.toml", "Cargo.lock"):
    shutil.copy(source / name, build / name)
path = build / "crates/logveil-cli/src/main.rs"
entry = "fn main() -> ExitCode {"
timed = """
fn main() -> ExitCode {
    let entered = std::time::SystemTime::now();
    let result = run_cli();
    let leaving = std::time::SystemTime::now();
    eprintln!("{} {}", entered.duration_since(std::time::UNIX_EPOCH).unwrap().as_nanos(), leaving.duration_since(std::time::UNIX_EPOCH).unwrap().as_nanos());
    result
}
fn run_cli() -> ExitCode {
"""
assert path.read_text().count(entry) == 1
path.write_text(path.read_text().replace(entry, timed))
control = build / "control.rs"
control.write_text("use std::process::ExitCode;" + timed + " ExitCode::SUCCESS }")
subprocess.run(["rustc", "-O", control, "-o", build / ("control" + suffix)], check=True)
subprocess.run(
    ["cargo", "build", "--release", "--locked", "--offline", "-p", "logveil-cli"],
    check=True,
    cwd=build,
)
programs = {
    "package": args.original.resolve(),
    "clean": args.clean.resolve(),
    "timed": build / ("target/release/logveil" + suffix),
    "control": build / ("control" + suffix),
}
flags = {"default": 0}
if os.name == "nt":
    flags["no-window"] = subprocess.CREATE_NO_WINDOW
cases = [(k, f) for k in programs for f in flags]
with args.output.open("x", newline="") as fp:
    writer = csv.writer(fp)
    writer.writerow(
        [
            "round",
            "build",
            "console",
            "spawn_ns",
            "entry_ns",
            "main_ns",
            "after_main_ns",
            "elapsed_ns",
            "status",
        ]
    )
    for i in range(args.rounds + 1):
        offset = i // 2 % len(cases)
        order = cases[offset:] + cases[:offset]
        for k, f in order[:: 1 if i % 2 == 0 else -1]:
            origin = time.time_ns()
            start = time.perf_counter_ns()
            p = subprocess.Popen(
                [programs[k], "--version"],
                creationflags=flags[f],
                stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )
            spawned = time.perf_counter_ns() - start
            try:
                out, err = p.communicate(timeout=6)
            except subprocess.TimeoutExpired:
                p.kill()
                p.communicate(timeout=6)
                writer.writerow(
                    [
                        i,
                        k,
                        f,
                        spawned,
                        "",
                        "",
                        "",
                        time.perf_counter_ns() - start,
                        "timeout",
                    ]
                )
                fp.flush()
                continue
            elapsed = time.perf_counter_ns() - start
            end = time.time_ns()
            if p.returncode or (
                k != "control" and not out.startswith(b"logveil 0.1.0-rc.")
            ):
                raise RuntimeError("Unexpected launch result")
            components = ["", "", ""]
            if k in ("timed", "control"):
                entry, leaving = map(int, err.split())
                components = [entry - origin, leaving - entry, end - leaving]
            if i:
                writer.writerow([i, k, f, spawned, *components, elapsed, "ok"])
                fp.flush()
