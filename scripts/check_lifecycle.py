"""Run controlled worker failures and verify that both SDKs reap their children."""

import json
import os
import subprocess
import tempfile
import time
from pathlib import Path

import psutil

root = Path.cwd()
suffix = ".exe" if os.name == "nt" else ""
version = json.loads((root / "package.json").read_bytes())["version"]
jar = root / f"integrations/java/client/target/logveil-client-{version}.jar"
cli = root / ("target/release/logveil" + suffix)
sources = root / "tests/lifecycle"
modes = {"startup", "badprobe", "gone", "exchange", "partial", "shutdown"}
with tempfile.TemporaryDirectory(prefix="logveil-lifecycle-") as temp:
    directory = Path(temp)
    worker = directory / ("worker" + suffix)
    go = directory / ("client" + suffix)
    subprocess.run(
        ["rustc", "--edition=2024", sources / "worker.rs", "-o", worker], check=True
    )
    subprocess.run(
        ["go", "build", "-o", go, sources / "clients.go"],
        cwd=root / "integrations/go",
        check=True,
    )
    subprocess.run(
        [
            "javac",
            "--release",
            "17",
            "-cp",
            jar,
            "-d",
            directory,
            sources / "Lifecycle.java",
        ],
        check=True,
    )
    for label, cmd in [
        ("go", [go]),
        ("java", ["java", "-cp", str(directory) + os.pathsep + str(jar), "Lifecycle"]),
    ]:
        case = directory / label
        case.mkdir()
        env = dict(
            os.environ,
            LOGVEIL_TEST_WORKER=str(worker),
            LOGVEIL_BIN=str(cli),
            LOGVEIL_TEST_DIRECTORY=str(case),
        )
        start = time.monotonic()
        result = subprocess.run(
            cmd, cwd=case, env=env, capture_output=True, timeout=55, check=False
        )
        if b"DEMO" in result.stdout + result.stderr or result.returncode:
            raise RuntimeError(label + " lifecycle or diagnostic failure")
        workers = dict(f.read_text().split() for f in case.glob("*.pid"))
        if set(workers) != modes:
            raise RuntimeError("Incomplete process test")
        for _ in range(50):
            if not any(psutil.pid_exists(int(pid)) for pid in workers.values()):
                break
            time.sleep(0.1)
        else:
            raise RuntimeError("Worker still alive")
        # Only terminate a disposable client that this test owns, after a real probe.
        with psutil.Popen(
            [*cmd, "idle"],
            env=env,
            cwd=case,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
        ) as parent:
            try:
                if parent.stdout.readline().strip() != b"ready":
                    raise RuntimeError("readiness")
                (child,) = parent.children()
                if Path(child.exe()).resolve() != cli.resolve():
                    raise RuntimeError("unexpected child")
            finally:
                if parent.is_running():
                    parent.kill()
                parent.wait(timeout=6)
            try:
                child.wait(timeout=6)
            except psutil.TimeoutExpired:
                child.kill()
                raise RuntimeError("child outlived disconnected parent") from None
        print(
            json.dumps(
                {
                    "client": label,
                    "modes": sorted(workers),
                    "remaining": 0,
                    "recovered": True,
                    "parent_exit_reaped": True,
                    "elapsed_s": round(time.monotonic() - start, 3),
                }
            )
        )
