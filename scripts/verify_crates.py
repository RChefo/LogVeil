"""Rehearse registry packaging with the four public Rust crates in a disposable copy."""

import argparse
import hashlib
import shutil
import subprocess
import tempfile
from pathlib import Path

from check_paths import check

CRATES = ("logveil-core", "logveil-config", "logveil-runtime", "logveil-cli")


def verify(dry_run, output=None):
    with tempfile.TemporaryDirectory(prefix="logveil-cargo-") as stage:
        root = Path(stage)
        for name in ("Cargo.toml", "Cargo.lock", "LICENSE"):
            shutil.copyfile(name, root / name)
        shutil.copytree(
            "crates", root / "crates", ignore=shutil.ignore_patterns("target")
        )
        # Cargo uses the local workspace registry only for publishable crates.
        for crate in CRATES:
            manifest = root / "crates" / crate / "Cargo.toml"
            text = manifest.read_text()
            (line,) = (
                line
                for line in text.splitlines()
                if line.startswith("publish.workspace")
            )
            manifest.write_text(text.replace(line, "publish = true"))
            shutil.copyfile("LICENSE", manifest.parent / "LICENSE")
        command = [
            "cargo",
            "package",
            "--offline",
            "--locked",
            "--allow-dirty",
            "--target-dir",
            str(root / "target"),
        ]
        for crate in CRATES:
            command.extend(["-p", crate])
        subprocess.run(command, cwd=root, check=True)
        files = list((root / "target/package").glob("*.crate"))
        if len(files) != len(CRATES):
            raise ValueError("Unexpected crate count")
        for path in sorted(files):
            data = path.read_bytes()
            check(path.name, data)
            print(path.name, hashlib.sha256(data).hexdigest())
            if output:
                output.mkdir(exist_ok=True, parents=True)
                shutil.copyfile(path, output / path.name)
        if dry_run:
            # Cargo publish uses a temporary staging area. Verify the package
            # files from the offline build above as well as the registry dry run.
            command[1:3] = ["publish", "--dry-run"]
            subprocess.run(command, cwd=root, check=True)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Check the live index with cargo publish --dry-run",
    )
    parser.add_argument("--output", type=Path)
    args = parser.parse_args()
    verify(args.dry_run, args.output)
