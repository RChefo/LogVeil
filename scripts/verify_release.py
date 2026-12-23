"""Install only the local packages into an isolated, disposable consumer."""

import argparse
import functools
import hashlib
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import venv
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from zipfile import ZipFile

from wheel_tests import stage_tests, validate_discovery

parser = argparse.ArgumentParser()
parser.add_argument("directory", type=Path)
parser.add_argument(
    "--wheelhouse", required=True, type=Path, help="Local optional OTel dependencies"
)
args = parser.parse_args()
dist = args.directory.resolve(strict=True)
env = dict(
    os.environ,
    PIP_NO_INDEX="1",
    PIP_DISABLE_PIP_VERSION_CHECK="1",
    PYTHONNOUSERSITE="1",
    GOPROXY="off",
)
for key in ("NODE_PATH", "PYTHONPATH", "VIRTUAL_ENV", "CARGO_TARGET_DIR"):
    env.pop(key, None)
for text in (dist / "SHA256SUMS.txt").read_text().splitlines():
    digest, name = text.split("  ")
    with (dist / name).open("rb") as fp:
        assert hashlib.file_digest(fp, "sha256").hexdigest() == digest
print("Verified SHA-256 manifest", flush=True)


def run(folder, cmd, **kwargs):
    result = subprocess.run(
        cmd, check=True, cwd=folder, env=env, timeout=300, capture_output=True, **kwargs
    )
    if "unittest" in cmd:
        validate_discovery(result)
    return result.stdout


def extract(folder, archive):
    with ZipFile(dist / archive) as z:
        assert z.testzip() is None
        z.extractall(folder)


def npm_install(folder, platform, arch):
    npm = shutil.which("npm")
    (wasm,) = dist.glob("rchefo-logveil-wasm-*.tgz")
    (folder / "package.json").write_text('{"private":true,"type":"module"}')
    run(
        folder,
        [
            npm,
            "install",
            "--no-fund",
            "--no-audit",
            "--offline",
            "--ignore-scripts",
            dist / f"logveil-node-{platform}-{arch}.tgz",
            wasm,
        ],
    )
    shutil.copy(Path(__file__).with_name("check_packaged.mjs"), folder / "main.mjs")


if sys.platform != "win32":
    raise SystemExit("Use the Linux consumer harness for non-Windows checks")
with tempfile.TemporaryDirectory(prefix="logveil-install-") as tmp:
    base = Path(tmp)
    cli = base / "cli"
    extract(cli, "logveil-cli-win32-x64.zip")
    binary = cli / "logveil.exe"
    env["LOGVEIL_BIN"] = str(binary)
    result = run(cli, [binary, "redact", "events.ndjson", "--config", "logveil.toml"])
    assert (
        b"DEMO" not in result and result.count(b"\n") == 3 and b"[REDACTED]" in result
    )
    print("CLI passed", flush=True)
    npm_install(base, "win32", "x64")
    run(base, ["node", "main.mjs"])
    print("Node and WebAssembly passed", flush=True)
    venv.create(base / "venv", with_pip=True)
    py = base / "venv/Scripts/python.exe"
    (wheel,) = dist.glob("*win_amd64.whl")
    run(base, [py, "-I", "-m", "pip", "install", "--no-index", "--no-deps", wheel])
    assert b"REDACTED" in run(
        base,
        [
            py,
            "-I",
            "-c",
            "from logveil_local import redact; print(redact({'token':'DEMO'}))",
        ],
    )
    suite = stage_tests(dist, base / "validation")
    run(base, [py, "-I", "-m", "unittest", "discover", "-s", suite])
    extract(base / "otel", "logveil-opentelemetry.zip")
    run(
        base,
        [
            py,
            "-I",
            "-m",
            "pip",
            "install",
            "--no-index",
            "--find-links",
            args.wheelhouse.resolve(),
            "opentelemetry-sdk==1.46.2",
        ],
    )
    run(base / "otel", [py, "-I", "example.py"])
    run(base / "otel", [py, "-I", "-m", "unittest", "discover", "-p", "test_export.py"])
    print("Python native and OTel passed", flush=True)
    extract(base / "action", "logveil-action.zip")
    env.update(
        GITHUB_WORKSPACE=str(cli),
        GITHUB_OUTPUT=str(cli / "stats"),
        LOGVEIL_INPUT="events.ndjson",
        LOGVEIL_OUTPUT="clean.ndjson",
    )
    run(cli, ["node", base / "action/run.mjs"])
    assert (cli / "stats").read_text().startswith("records=3\n")
    assert b'"password":"[REDACTED]"' in (cli / "clean.ndjson").read_bytes()
    print("Action passed", flush=True)
    extract(base / "go", "logveil-go.zip")
    run(base / "go", ["go", "test", "-count=1", "./..."])
    assert b"REDACTED" in run(base / "go", ["go", "run", "./cmd/example"])
    print("Go passed", flush=True)
    extract(base / "java", "logveil-java.zip")
    (jar,) = (base / "java/lib").glob("logveil-client-*.jar")
    assert b"REDACTED" in run(base / "java", ["java", "-cp", jar, "Example.java"])
    run(base / "java", [shutil.which("mvn"), "-B", "-o", "verify"])
    print("Java and Spring passed", flush=True)
    extract(base / "web", "logveil-web.zip")
    with ThreadingHTTPServer(
        ("127.0.0.1", 0),
        functools.partial(SimpleHTTPRequestHandler, directory=str(base / "web")),
    ) as server:
        thread = threading.Thread(target=server.serve_forever, daemon=True)
        thread.start()
        try:
            run(
                base,
                [
                    "node",
                    Path(__file__).resolve().with_name("installed-web.mjs"),
                    "http://127.0.0.1:" + str(server.server_address[1]),
                ],
            )
        finally:
            server.shutdown()
            thread.join()
    print("Extracted web app, offline editing and docs passed", flush=True)
    if (dist / "logveil-source.zip").exists():
        extract(base / "src", "logveil-source.zip")
        run(
            base / "src",
            ["cargo", "build", "--locked", "--offline", "-p", "logveil-cli"],
        )
        assert b"[REDACTED]" in run(
            base / "src",
            [base / "src/target/debug/logveil.exe", "redact"],
            input=b'{"token":"DEMO"}',
        )
        run(
            base / "src",
            [
                shutil.which("npm"),
                "ci",
                "--ignore-scripts",
                "--no-audit",
                "--no-fund",
                "--offline",
            ],
        )
        run(base / "src", [shutil.which("npm"), "run", "build:sdk"])
        run(base / "src", [shutil.which("npm"), "run", "build:wasm"])
        run(base / "src", [shutil.which("npm"), "run", "build:web"])
        print("Source builds independently", flush=True)
