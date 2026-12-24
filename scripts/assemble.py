"""Collect only artifacts from one complete Checks run. No registry writes."""

import argparse
import json
import os
import shutil
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path

import check_paths
from check_bundle import check_wheel, digest, require

TARGETS = {
    "win32-x64": ("x86_64-pc-windows-msvc", "win_amd64"),
    "win32-arm64": ("aarch64-pc-windows-msvc", "win_arm64"),
    "linux-x64": ("x86_64-unknown-linux-gnu", "x86_64"),
    "linux-arm64": ("aarch64-unknown-linux-gnu", "aarch64"),
    "darwin-x64": ("x86_64-apple-darwin", "x86_64"),
    "darwin-arm64": ("aarch64-apple-darwin", "arm64"),
}


def checksum(path):
    return digest(path.read_bytes())


def pack_node(archives, out):
    """Keep one npm version and one API. Never download addons at install time."""
    metadata = Path("packages/typescript/package.json").read_bytes()
    version = json.loads(metadata)["version"]
    require(set(archives) == set(TARGETS), "native platform set")
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        dist = stage / "dist"
        dist.mkdir()
        notices = []
        choices = []
        for tag, path in sorted(archives.items()):
            prefix = f"logveil-{version}-{tag}/"
            with tarfile.open(path) as tar:

                def read(name, prefix=prefix):
                    member = tar.getmember(prefix + name)
                    require(member.isfile(), "native package file")
                    return tar.extractfile(member).read()

                require(
                    json.loads(read("sdk/package.json")) == json.loads(metadata),
                    "Node metadata",
                )
                typings = read("sdk/dist/index.d.ts").replace(b"\r\n", b"\n")
                if (dist / "index.d.ts").exists():
                    require(
                        (dist / "index.d.ts").read_bytes() == typings,
                        "SDK declarations",
                    )
                (dist / "index.d.ts").write_bytes(typings)
                (dist / tag).mkdir()
                for name in ("index.js", "logveil.node"):
                    (dist / tag / name).write_bytes(read("sdk/dist/" + name))
                notices.append(tag.encode() + b"\n" + read("THIRD-PARTY.txt"))
                choices.append(
                    f"  case '{tag}': sdk = require('./{tag}/index.js'); break"
                )
        loader = [
            "'use strict'",
            "let sdk",
            "switch (process.platform + '-' + process.arch) {",
            *choices,
            "  default: throw new Error('Unsupported LogVeil platform')",
            "}",
            "exports.LogVeilError = sdk.LogVeilError",
            "exports.createRedactor = sdk.createRedactor",
        ]
        (dist / "index.js").write_bytes(("\n".join(loader) + "\n").encode())
        package = json.loads(metadata)
        require(package.pop("private") is True, "private development package")
        require(package["publishConfig"] == {"access": "public", "tag": "next"}, "preview tag")
        (stage / "package.json").write_text(json.dumps(package, indent=2) + "\n")
        (stage / "THIRD-PARTY.txt").write_bytes(b"\n\n".join(notices))
        shutil.copyfile("LICENSE", stage / "LICENSE")
        subprocess.run(
            [
                shutil.which("npm"),
                "pack",
                "--offline",
                "--ignore-scripts",
                "--pack-destination",
                out.resolve(),
            ],
            cwd=stage,
            check=True,
        )


def collect(raw, out, run):
    revision = subprocess.check_output(["git", "rev-parse", "HEAD"], text=True).strip()
    require(
        not subprocess.check_output(["git", "status", "--porcelain"]), "clean checkout"
    )
    require(revision == os.getenv("GITHUB_SHA", revision), "checkout")
    out.mkdir(parents=True)
    version = json.loads(Path("package.json").read_bytes())["version"]
    py_version = version.replace("-rc.", "rc")
    archives = {}
    for record in sorted(raw.glob("native-*/**/build.json")):
        native = json.loads(record.read_bytes())
        (tag,) = [k for k, (host, _) in TARGETS.items() if host == native["target"]]
        require(
            tag not in archives and native["run_id"] == run,
            "unique run and native target",
        )
        require(
            native["source"] == revision and native["modified"] is False,
            "source revision",
        )
        require(
            native["locks"]
            == {f: checksum(Path(f)) for f in ("Cargo.lock", "package-lock.json")},
            "dependency locks",
        )
        root = record.relative_to(raw).parts[0]
        source = raw / root
        name = f"logveil-{version}-{tag}.tar.gz"
        (archive,) = source.rglob(name)
        require(
            native["subject"] == name and checksum(archive) == native["sha256"],
            "native digest",
        )
        sbom = record.with_name("native.cdx.json")
        require(checksum(sbom) == native["native_cdx_sha256"], "native SBOM")
        (wheel,) = source.rglob(f"logveil_sdk-{py_version}-*.whl")
        require(wheel.stem.endswith(TARGETS[tag][1]), "wheel architecture")
        with zipfile.ZipFile(wheel) as z:
            check_wheel(z)
        for file in (record, sbom, record.with_name("platform.json")):
            shutil.copyfile(file, out / (tag + "-" + file.name))
        for file in (archive, wheel):
            require(not (out / file.name).exists(), "duplicate package")
            shutil.copy(file, out)
        if tag == "linux-x64":
            for suffix, names in [
                ("jar", ("client", "spring-boot")),
                ("crate", ("core", "config", "runtime", "cli")),
            ]:
                for name in names:
                    (item,) = source.rglob(f"logveil-{name}-{version}.{suffix}")
                    shutil.copyfile(item, out / item.name)
        archives[tag] = archive
    pack_node(archives, out)
    for group, count in [
        ("browser", 5),
        ("container-amd64", 1),
        ("container-arm64", 1),
    ]:
        (manifest,) = raw.glob(f"{group}-*/**/SHA256SUMS")
        lines = manifest.read_text().splitlines()
        require(len(lines) == count, "browser or container count")
        for line in lines:
            sha, name = line.split()
            require(
                Path(name).name == name and not (out / name).exists(), "artifact name"
            )
            item = manifest.parent / name
            require(checksum(item) == sha, "asset digest")
            shutil.copyfile(item, out / name)
    subprocess.run(
        ["git", "archive", "--format=zip", "-o", out / "logveil-source.zip", revision],
        check=True,
    )
    subprocess.run(
        [
            "git",
            "archive",
            "--format=zip",
            "-o",
            out / "logveil-docs.zip",
            revision,
            "*.md",
            "docs",
            "presets",
            "benchmarks",
            "LICENSE",
            "LICENSE-MIT",
            "LICENSE-APACHE",
        ],
        check=True,
    )
    for name in ("LICENSE", "LICENSE-MIT", "LICENSE-APACHE", "INSTALL.md", "RELEASE_NOTES.md"):
        shutil.copyfile(name, out / name)
    for name in ("sbom.cdx.json", "optional-notices.txt", "dependencies.csv"):
        shutil.copyfile(Path("docs/launch", name), out / name)
    with zipfile.ZipFile(out / "logveil-source.zip") as source:
        for group in ("java", "go", "opentelemetry"):
            prefix = "integrations/" + group + "/"
            with zipfile.ZipFile(out / f"logveil-{group}.zip", "x", zipfile.ZIP_DEFLATED) as sdk:
                for name in source.namelist():
                    if name.startswith(prefix) and not name.endswith("/") and name != prefix + "LICENSE":
                        sdk.writestr(name[len(prefix):], source.read(name))
                sdk.write("LICENSE")
                if group != "go":
                    sdk.write(out / "optional-notices.txt", "optional-notices.txt")
                if group == "java":
                    for jar in sorted(out.glob("*.jar")):
                        sdk.write(jar, "lib/" + jar.name)
    evidence = {"source": revision, "run_id": run, "version": version, "signed": False}
    (out / "revision.json").write_bytes(
        (json.dumps(evidence, indent=2) + "\n").encode()
    )
    check_paths.verify(out)
    (out / "SHA256SUMS.txt").write_text(
        "".join(
            f"{checksum(f)}  {f.name}\n"
            for f in sorted(out.iterdir())
            if f.name != "SHA256SUMS.txt"
        ),
        newline="\n",
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("raw", type=Path)
    parser.add_argument("output", type=Path)
    parser.add_argument("run_id", type=int)
    args = parser.parse_args()
    collect(args.raw, args.output, str(args.run_id))
