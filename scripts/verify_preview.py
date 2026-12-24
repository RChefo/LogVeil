"""Check the expected revision, immutable manifest and exact local file set."""

import argparse
import json
import re
from pathlib import Path

from check_bundle import digest, require


def verify(folder, revision, run, sha256):
    manifest = folder / "SHA256SUMS.txt"
    raw = manifest.read_bytes()
    require(digest(raw) == sha256, "approved checksum list")
    files = set()
    for line in raw.decode("ascii").splitlines():
        match = re.fullmatch(r"([a-f0-9]{64})  ([A-Za-z0-9][A-Za-z0-9_.-]*)", line)
        require(match is not None, "manifest format")
        checksum, name = match.groups()
        file = folder / name
        require(name not in files and not file.is_symlink(), "unique regular files")
        require(digest(file.read_bytes()) == checksum, "asset digest")
        files.add(name)
    require(files | {manifest.name} == {f.name for f in folder.iterdir()}, "asset set")
    record = json.loads((folder / "revision.json").read_bytes())
    version = json.loads(Path("package.json").read_bytes())["version"]
    require(
        record
        == {"source": revision, "run_id": run, "version": version, "signed": False},
        "build record",
    )
    print("Verified", len(files), "unsigned inputs from", revision)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("folder", type=Path)
    parser.add_argument("revision")
    parser.add_argument("run")
    parser.add_argument("sha256")
    args = parser.parse_args()
    verify(args.folder, args.revision, args.run, args.sha256)
