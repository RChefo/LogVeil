"""Rebuild paired measurement programs against the pinned private rc.1 snapshot."""

import argparse
import subprocess
from hashlib import sha256
from pathlib import Path
from shutil import copyfile
from tempfile import TemporaryDirectory
from zipfile import ZipFile

parser = argparse.ArgumentParser()
parser.add_argument(
    "--baseline", type=Path, default=Path("delivery/logveil-0.1.0-rc.1-source.zip")
)
args = parser.parse_args()
if (
    sha256(args.baseline.read_bytes()).hexdigest()
    != "f24288b4f9df50d70bf2433b23ac449cb42bd4819528d025ff2a0a228bc4b605"
):
    raise SystemExit("Use the original local rc.1 source archive")

here = Path("benchmarks/probe")
with TemporaryDirectory() as tmp:
    with ZipFile(args.baseline) as source:
        source.extractall(tmp)
    old = Path(tmp) / "LogVeil/benchmarks/probe"
    (old / "src").mkdir(parents=True)
    for rel in ("Cargo.toml", "src/main.rs"):
        copyfile(here / rel, old / rel)
    copyfile("benchmarks/phase2/before.lock", old / "Cargo.lock")
    for name in ("flat.json", "nested.json"):
        if (old.parent / name).read_bytes().strip() != (
            here.parent / name
        ).read_bytes().strip():
            raise SystemExit("Fixture mismatch")
    for version, path in (("before", old), ("after", here)):
        for alloc in (False, True):
            label = version + ("-alloc" if alloc else "")
            subprocess.run(
                [
                    "cargo",
                    "build",
                    "--release",
                    "--locked",
                    "--manifest-path",
                    path / "Cargo.toml",
                    "--target-dir",
                    "target/phase2-" + label,
                    *(["--features", "allocations"] if alloc else []),
                ],
                check=True,
            )
