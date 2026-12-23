"""Prepare a small, isolated scratch image context from local release artifacts."""

import argparse
import shutil
import subprocess
from pathlib import Path

parser = argparse.ArgumentParser()
parser.add_argument("--arch", choices=["amd64", "arm64"], default="amd64")
arch = parser.parse_args().arch
triple = {"amd64": "x86_64", "arm64": "aarch64"}[arch] + "-unknown-linux-musl"
exe = Path("target", triple, "release/logveil")
ctx = Path("target/docker-context")
out = ctx / "bin" / arch
out.mkdir(exist_ok=True, parents=True)
shutil.copyfile(exe, out / "logveil")
(out / "logveil").chmod(0o755)
shutil.copy("LICENSE", ctx)
shutil.copy("integrations/docker/Dockerfile", ctx)
(ctx / "presets").mkdir(exist_ok=True)
for file in Path("presets").glob("*.json"):
    shutil.copy(file, ctx / "presets")
notices = subprocess.check_output(
    [
        "node",
        "--input-type=module",
        "-e",
        f"import {{notices}} from './scripts/notices.mjs'; process.stdout.write(notices(false,true,false,'{triple}'))",
    ]
)
(out / "THIRD-PARTY.txt").write_bytes(notices)
print("Ready", ctx, arch)
