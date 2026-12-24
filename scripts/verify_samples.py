"""Install ten independent consumers. Run from the root after building both SDKs."""

import json
import os
import shutil
import subprocess
import venv
from pathlib import Path
from tempfile import TemporaryDirectory

base = Path(__file__).resolve().parents[1]
samples = base / "examples/standalone"
version = json.loads((base / "package.json").read_bytes())["version"].replace(
    "-rc.", "rc"
)
(wheel,) = Path(os.environ.get("LOGVEIL_WHEEL_DIR", base / "target/wheels")).glob(
    f"logveil_sdk-{version}-*.whl"
)
npm = shutil.which("npm.cmd" if os.name == "nt" else "npm")
assert npm
env = dict(os.environ)
for key in ("NODE_PATH", "PYTHONPATH", "VIRTUAL_ENV"):
    env.pop(key, None)
env.update(
    PYTHONNOUSERSITE="1",
    PIP_DISABLE_PIP_VERSION_CHECK="1",
    CARGO_TARGET_DIR=str(base / "target/samples"),
)


def run(cwd, *cmd):
    subprocess.run(cmd, cwd=cwd, env=env, check=True, timeout=240)


for name in ("rust", "tracing"):
    run(samples / name, "cargo", "run", "--locked", "--quiet")
    print(name, "OK", flush=True)

# Copy only SDK distribution files. No ancestor workspace or root node_modules.
with TemporaryDirectory(prefix="local-consumers-") as work:
    # Temporary roots may be junctions on Windows or /var aliases on macOS.
    tmp = Path(work).resolve(strict=True)
    sdk = tmp / "packages/typescript"
    shutil.copytree(base / "packages/typescript/dist", sdk / "dist")
    shutil.copy(base / "packages/typescript/package.json", sdk)
    for name in (
        "javascript",
        "typescript",
        "express",
        "fastify",
        "nestjs",
        "pino",
        "winston",
    ):
        app = tmp / "examples/standalone" / name
        shutil.copytree(
            samples / name, app, ignore=shutil.ignore_patterns("node_modules", "dist")
        )
        lock = json.loads((app / "package-lock.json").read_text())["packages"][
            "node_modules/@rchefo/logveil"
        ]
        if not lock.get("link") or not (app / lock["resolved"]).samefile(sdk):
            raise RuntimeError("Expected a local SDK")
        run(
            app,
            npm,
            "ci",
            "--no-fund",
            "--no-audit",
            "--ignore-scripts",
            "--prefer-offline",
        )
        assert (app / "node_modules/@rchefo/logveil").samefile(sdk)
        run(app, npm, "test")
        print(name, "OK", flush=True)
    py = tmp / "python"
    venv.create(py, with_pip=True)
    interpreter = py / ("Scripts/python.exe" if os.name == "nt" else "bin/python")
    shutil.copy(samples / "python/main.py", py)
    run(py, interpreter, "-I", "-m", "pip", "install", "--no-index", "--no-deps", wheel)
    run(py, interpreter, "-I", "main.py")
    print("python OK", flush=True)
