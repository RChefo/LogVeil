"""Isolate the effect of crate metadata on the RC3 / RC4 Windows probe."""

import argparse
import csv
import hashlib
import io
import json
import os
import struct
import subprocess
from pathlib import Path
from zipfile import ZipFile

import psutil

RC3 = "8a15182fbc92b24dd791072e3a1feef31097f7ca"
RC4 = "32bb4228a5028751c8e013f446ae8eead41ef62c"


def digest(data):
    return hashlib.sha256(data).hexdigest()


def code(exe):
    """Compare PE executable instructions separately from timestamp/debug records."""
    raw = exe.read_bytes()
    pe = struct.unpack_from("<I", raw, 60)[0]
    assert raw[pe : pe + 4] == b"PE\0\0"
    sections = struct.unpack_from("<H", raw, pe + 6)[0]
    start = pe + 24 + struct.unpack_from("<H", raw, pe + 20)[0]
    for offset in range(start, start + 40 * sections, 40):
        name, size, _, length, position = struct.unpack_from("<8sIIII", raw, offset)
        if name.rstrip(b"\0") == b".text":
            assert 0 < size <= length and position + size <= len(raw)
            return raw[position : position + size]
    raise ValueError("Missing executable code section")


def snapshot(rev):
    archive = subprocess.check_output(
        [
            "git",
            "archive",
            "--format=zip",
            rev,
            "Cargo.toml",
            "crates/logveil-core",
            "benchmarks/probe",
            "benchmarks/flat.json",
            "benchmarks/nested.json",
        ]
    )
    with ZipFile(io.BytesIO(archive)) as z:
        return {p: z.read(p) for p in z.namelist() if not p.endswith("/")}


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("output", type=Path)
    args = parser.parse_args()
    if os.name != "nt":
        parser.error("This PE comparison is specific to Windows")
    dest = args.output.resolve()
    dest.mkdir(parents=True, exist_ok=False)
    source = dest / "source"
    inputs = {RC3: snapshot(RC3), RC4: snapshot(RC4)}
    assert inputs[RC3].keys() == inputs[RC4].keys()
    changes = {"Cargo.toml", "benchmarks/probe/Cargo.lock"}
    for path, data in inputs[RC3].items():
        expected = (
            data.replace(b"0.1.0-rc.3", b"0.1.0-rc.4") if path in changes else data
        )
        assert expected == inputs[RC4][path], path
    env = dict(os.environ)
    for key in list(env):
        if key.startswith(
            ("CARGO_PROFILE_", "CARGO_TARGET_", "CARGO_BUILD_")
        ) or key in (
            "RUSTFLAGS",
            "CARGO_ENCODED_RUSTFLAGS",
            "RUSTC_WRAPPER",
            "RUSTC_WORKSPACE_WRAPPER",
        ):
            del env[key]
    env.update(CARGO_INCREMENTAL="0", CARGO_NET_OFFLINE="true")
    compiler = subprocess.check_output(["rustc", "-vV"], text=True, env=env)
    process = psutil.Process()
    available = process.cpu_affinity()
    cpu = available[min(4, len(available) - 1)]
    result = {
        "rustc": compiler.splitlines(),
        "cpu_index": cpu,
        "rc3": RC3,
        "rc4": RC4,
        "build": "cargo build --offline --locked --release, incremental disabled",
        "code": {},
        "changes": sorted(changes),
    }
    # Identical source, build and output paths in every compilation. Each target
    # directory is new. Preserve it for inspection outside the timed run.
    target = dest / "build"
    programs = {}
    for name, revision, meta in (
        ("rc3", RC3, RC3),
        ("rc4", RC4, RC4),
        ("rc4_with_rc3_metadata", RC4, RC3),
        ("rc3_with_rc4_metadata", RC3, RC4),
    ):
        for path in inputs[revision]:
            file = source / path
            file.parent.mkdir(parents=True, exist_ok=True)
            file.write_bytes(inputs[meta if path in changes else revision][path])
        with (dest / (name + ".log")).open("wb") as log:
            subprocess.run(
                [
                    "cargo",
                    "build",
                    "--offline",
                    "--locked",
                    "--release",
                    "--verbose",
                    "--manifest-path",
                    "benchmarks/probe/Cargo.toml",
                    "--target-dir",
                    target,
                ],
                check=True,
                cwd=source,
                env=env,
                stderr=log,
                timeout=360,
            )
        saved = dest / name
        assert target.resolve().parent == saved.resolve().parent == dest
        target.rename(saved)
        exe = saved / "release/logveil-probe.exe"
        programs[name] = exe
        text = code(exe)
        result["code"][name] = {"bytes": len(text), "sha256": digest(text)}
        print(name, digest(text), flush=True)
    (dest / "builds.json").write_text(json.dumps(result, indent=2) + "\n")
    with (dest / "rates.csv").open("x", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(
            [
                "case",
                "round",
                "order",
                "variant",
                "records_s",
                "MB_s",
                "cpu_pct",
                "mean_ns",
                "p50_ns",
                "p95_ns",
                "p99_ns",
            ]
        )
        try:
            process.cpu_affinity([cpu])
            names = list(programs)
            for i in range(12):
                for shape in ["flat", "nested"] if i % 2 == 0 else ["nested", "flat"]:
                    # Each build occupies each position three times per input.
                    order = names[i % 4 :] + names[: i % 4]
                    for pos, name in enumerate(order):
                        metrics = (
                            subprocess.check_output(
                                [programs[name], shape, "1000000", "50000", "1"],
                                env=env,
                                text=True,
                                timeout=60,
                            )
                            .strip()
                            .split(",")
                        )
                        assert len(metrics) == 7 and float(metrics[0]) > 0
                        writer.writerow([shape, i + 1, pos + 1, name, *metrics])
                        f.flush()
        finally:
            process.cpu_affinity(available)


if __name__ == "__main__":
    main()
