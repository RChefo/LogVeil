"""Inspect cross-built CLI file headers. A header check does not establish runtime support."""

import json
import struct
from hashlib import sha256
from pathlib import Path


def header(data):
    if data[:2] == b"MZ":
        offset = struct.unpack_from("<I", data, 60)[0]
        assert data[offset : offset + 4] == b"PE\0\0"
        return "PE", {0x8664: "x86_64", 0xAA64: "aarch64"}[
            struct.unpack_from("<H", data, offset + 4)[0]
        ]
    if data[:4] == b"\x7fELF":
        assert data[4:6] == b"\x02\x01"
        return "ELF", {62: "x86_64", 183: "aarch64"}[
            struct.unpack_from("<H", data, 18)[0]
        ]
    assert data[:4] == b"\xcf\xfa\xed\xfe"
    return "Mach-O", {0x1000007: "x86_64", 0x100000C: "aarch64"}[
        struct.unpack_from("<I", data, 4)[0]
    ]


entries = []
for triple in (
    "x86_64-pc-windows-msvc",
    "aarch64-pc-windows-gnullvm",
    "x86_64-unknown-linux-musl",
    "aarch64-unknown-linux-musl",
    "x86_64-apple-darwin",
    "aarch64-apple-darwin",
):
    base = (
        Path("target")
        if triple == "x86_64-pc-windows-msvc"
        else Path("target") / triple
    )
    data = (
        base / "release" / ("logveil.exe" if "windows" in triple else "logveil")
    ).read_bytes()
    kind, arch = header(data)
    expected = "PE" if "windows" in triple else "ELF" if "linux" in triple else "Mach-O"
    assert triple.startswith(arch + "-") and kind == expected
    entries.append(
        {
            "target": triple,
            "format": kind,
            "cpu": arch,
            "bytes": len(data),
            "sha256": sha256(data).hexdigest(),
        }
    )
    print(triple, kind, arch, len(data))
Path("docs/phase4/cli-builds.json").write_text(json.dumps(entries, indent=2) + "\n")
