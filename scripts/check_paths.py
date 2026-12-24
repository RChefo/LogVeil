"""Reject local paths, private files and development caches in release payloads."""

import io
import re
import sys
import tarfile
import zipfile
from pathlib import Path, PurePosixPath

LOCAL = re.compile(
    rb"(?:[a-z]:[\\/]+(?:users|tools[\\/]+logveil)(?:[\\/]+)|"
    rb"/mnt/[a-z]/tools/logveil/|/(?:home|users)/[^/\s]+/\.cargo/|"
    rb"/(?:home|users)/runner/work/|[a-z]:[\\/]+a[\\/]+logveil[\\/]+|"
    rb"path\+file://[^\s\"]+/crates/)",
    re.IGNORECASE,
)
BLOCKED = {
    ".npmrc",
    ".pypirc",
    ".netrc",
    ".git",
    ".local",
    ".venv",
    "__pycache__",
    ".env",
    "credentials.toml",
}


def check(name, payload, depth=0):
    parts = PurePosixPath(name.replace("\\", "/")).parts
    if depth > 8 or ".." in parts or any(p.lower() in BLOCKED for p in parts):
        raise ValueError(f"Unexpected archive entry in {name}")
    if payload.startswith(b"PK\x03\x04") and zipfile.is_zipfile(io.BytesIO(payload)):
        with zipfile.ZipFile(io.BytesIO(payload)) as z:
            for entry in z.infolist():
                check(entry.filename, z.read(entry), depth + 1)
        return
    if payload[257:262] == b"ustar" or payload.startswith(b"\x1f\x8b"):
        with tarfile.open(fileobj=io.BytesIO(payload), mode="r:*") as archive:
            for entry in archive:
                if entry.isfile():
                    check(entry.name, archive.extractfile(entry).read(), depth + 1)
        return
    if LOCAL.search(payload) or (
        b"\x00" in payload and LOCAL.search(payload.replace(b"\x00", b""))
    ):
        raise ValueError(f"Machine-specific path in {name}")


def verify(folder):
    for item in Path(folder).iterdir():
        if item.is_file():
            check(item.name, item.read_bytes())
    print("Release payload path checks passed")


if __name__ == "__main__":
    verify(sys.argv[1])
