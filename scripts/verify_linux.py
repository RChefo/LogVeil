"""WSL x64 installation rehearsal, with optional explicit QEMU user-mode checks."""

import argparse
import os
import shutil
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZipFile

from wheel_tests import stage_tests, validate_discovery

ap = argparse.ArgumentParser()
ap.add_argument("directory", type=Path)
ap.add_argument("--wheelhouse", required=True, type=Path)
ap.add_argument("--node", required=True, type=Path)
ap.add_argument("--npm-cli", required=True, type=Path)
ap.add_argument("--arm-node", type=Path)
ap.add_argument("--qemu", type=Path)
ap.add_argument("--sysroot", type=Path)
args = ap.parse_args()
root = Path.cwd()
dist = args.directory.resolve(strict=True)
for arch, cpu in [("x86_64", "x64"), ("aarch64", "arm64")]:
    arm = cpu == "arm64"
    if arm and not args.qemu:
        continue
    runner = [args.qemu.resolve(), "-L", args.sysroot.resolve()] if arm else []
    node = (args.arm_node if arm else args.node).resolve()
    with tempfile.TemporaryDirectory(prefix="logveil-") as tmp:
        folder = Path(tmp)

        def run(cmd, folder=folder, **kwargs):
            result = subprocess.run(
                cmd, cwd=folder, capture_output=True, check=True, timeout=150, **kwargs
            )
            if "unittest" in cmd:
                validate_discovery(result)
            return result.stdout

        for path, sub in [
            (f"logveil-cli-linux-{cpu}.zip", "cli"),
            ("logveil-action.zip", "action"),
            ("logveil-opentelemetry.zip", "otel"),
        ]:
            with ZipFile(dist / path) as archive:
                archive.extractall(folder / sub)
        cli = folder / "cli/logveil"
        cli.chmod(0o755)
        raw = b'{"token":"DEMO","id":42}\n'
        expected = b'{"token":"[REDACTED]","id":42}\n'
        assert run([*runner, cli, "redact"], input=raw) == expected
        print(cpu, "CLI passed", flush=True)
        app = folder / "app"
        app.mkdir()
        (app / "package.json").write_text('{"private":true,"type":"module"}')
        shutil.copy(root / "scripts/check_packaged.mjs", app / "main.mjs")
        (wasm,) = dist.glob("rchefo-logveil-wasm-*.tgz")
        run(
            [
                *runner,
                node,
                args.npm_cli.resolve(),
                "install",
                "--prefix",
                app,
                "--cache",
                folder / "cache",
                "--offline",
                "--ignore-scripts",
                "--no-fund",
                "--no-audit",
                dist / f"logveil-node-linux-{cpu}.tgz",
                wasm,
            ]
        )
        run([*runner, node, "app/main.mjs"])
        (folder / "event").write_bytes(raw)
        env = dict(
            os.environ,
            GITHUB_WORKSPACE=str(folder),
            GITHUB_OUTPUT=str(folder / "stats"),
            LOGVEIL_INPUT="event",
            LOGVEIL_OUTPUT="clean",
        )
        run([*runner, node, "action/run.mjs"], env=env)
        assert (folder / "clean").read_bytes() == expected
        print(cpu, "Node, WASM and action passed", flush=True)
        dest = folder / "site"
        (wheel,) = dist.glob("*linux*_" + arch + ".whl")
        wheel_platform = wheel.stem.rsplit("-", 1)[-1].split(".")[0]
        run(
            [
                "python3",
                "-m",
                "pip",
                "install",
                "--no-index",
                "--no-compile",
                "--only-binary=:all:",
                "--platform",
                wheel_platform,
                "--target",
                dest,
                "--find-links",
                args.wheelhouse.resolve(),
                wheel,
                "opentelemetry-sdk==1.46.2",
            ]
        )
        pyenv = dict(os.environ, PYTHONPATH=str(dest), PYTHONNOUSERSITE="1")
        if arm:
            pyenv["PYTHONHOME"] = str(args.sysroot.resolve())
        python = args.sysroot.resolve() / "bin/python3.13" if arm else "python3"
        assert b"[REDACTED]" in run([*runner, python, "otel/example.py"], env=pyenv)
        run([*runner, python, "-m", "unittest", "discover", "-s", "otel"], env=pyenv)
        run(
            [
                *runner,
                python,
                "-m",
                "unittest",
                "discover",
                "-s",
                stage_tests(dist, folder / "validation"),
            ],
            env=pyenv,
        )
        print(cpu, "Python wheel and OTel passed", flush=True)
