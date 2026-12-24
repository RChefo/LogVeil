"""Measure wall time through exit on fresh processes with two persistent SDK exchanges."""

import json
import os
import platform
import statistics
import subprocess
import tempfile
import time
from pathlib import Path

import psutil

ROOT = Path.cwd()
VERSION = json.loads(Path("package.json").read_bytes())["version"]
CLI = (ROOT / "target/release/logveil.exe").resolve(strict=True)
JAR = (ROOT / f"integrations/java/client/target/logveil-client-{VERSION}.jar").resolve(
    strict=True
)
SOURCES = ROOT / "tests/lifecycle"
OUT = ROOT / "target/validation/windows-startup.json"
OUT.parent.mkdir(parents=True, exist_ok=True)


def measure(command, cwd, version):
    start = time.perf_counter()
    with psutil.Popen(
        command,
        cwd=cwd,
        stdout=subprocess.PIPE,
        stderr=subprocess.PIPE,
        env=dict(os.environ, LOGVEIL_BIN=str(CLI)),
        creationflags=subprocess.CREATE_NO_WINDOW,
    ) as proc:
        opened = time.perf_counter()
        result = {"create_ms": round(1000 * (opened - start), 3)}
        try:
            out, err = proc.communicate(timeout=12)
            result["ok"] = (
                proc.returncode == 0
                and not err
                and (
                    out.strip() == f"logveil {VERSION}".encode() if version else not out
                )
            )
        except subprocess.TimeoutExpired:
            result["ok"] = False
            result["timeout"] = True
            try:
                result["threads"] = proc.num_threads()
                result["cpu_s"] = sum(proc.cpu_times()[:2])
                descendants = proc.children(recursive=True)
            except psutil.NoSuchProcess:
                descendants = []
            proc.kill()
            for child in descendants:
                try:
                    child.kill()
                except psutil.NoSuchProcess:
                    pass
            proc.communicate(timeout=5)
        result["wall_ms"] = round(1000 * (time.perf_counter() - start), 3)
        return result


def main():
    if os.name != "nt":
        raise SystemExit("Windows only")
    with tempfile.TemporaryDirectory() as tmp:
        folder = Path(tmp)
        control = folder / "control.exe"
        go = folder / "go-client.exe"
        (folder / "control.rs").write_text("fn main() {}")
        subprocess.run(
            ["rustc", "-O", "control.rs", "-o", control], cwd=folder, check=True
        )
        subprocess.run(
            ["go", "build", "-o", go, SOURCES / "clients.go"],
            cwd=ROOT / "integrations/go",
            check=True,
        )
        subprocess.run(
            [
                "javac",
                "--release",
                "17",
                "-cp",
                JAR,
                "-d",
                folder,
                SOURCES / "Lifecycle.java",
            ],
            check=True,
        )
        commands = [
            ("control", [control]),
            ("cli", [CLI, "--version"]),
            ("go", [go, "probe"]),
            ("java", ["java", "-cp", f"{folder};{JAR}", "Lifecycle", "probe"]),
        ]
        series = {name: [] for name, _ in commands}
        metrics = {
            "version": VERSION,
            "windows": platform.version(),
            "arch": platform.machine(),
            "logical_cpus": psutil.cpu_count(),
            "samples": series,
            "system": [],
        }
        psutil.cpu_percent()
        for i in range(20):
            for name, command in commands[i % 4 :] + commands[: i % 4]:
                series[name].append(measure(command, folder, name == "cli"))
            disk = psutil.disk_io_counters()
            metrics["system"].append(
                {
                    "cpu_pct": psutil.cpu_percent(),
                    "memory_pct": psutil.virtual_memory().percent,
                    "disk_read_bytes": disk.read_bytes if disk else None,
                    "disk_write_bytes": disk.write_bytes if disk else None,
                    "context_switches": psutil.cpu_stats().ctx_switches,
                }
            )
            OUT.write_text(json.dumps(metrics, indent=2) + "\n", encoding="utf8")
        for name, rows in series.items():
            times = [row["wall_ms"] for row in rows]
            print(
                name,
                "median_ms",
                round(statistics.median(times), 3),
                "max_ms",
                max(times),
            )
        if not all(r["ok"] for rows in series.values() for r in rows):
            raise SystemExit("Startup or processing failed")


if __name__ == "__main__":
    main()
