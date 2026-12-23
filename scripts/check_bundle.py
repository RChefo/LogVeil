"""Check the local manifest, package payloads and cross-artifact consistency."""

import argparse
import base64
import csv
import hashlib
import io
import json
import tarfile
import zipfile
from pathlib import Path, PurePosixPath

import check_paths


def require(condition, name):
    if not condition:
        raise ValueError("Candidate check failed: " + name)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def single(paths, suffix):
    (entry,) = [p for p in paths if p.endswith(suffix)]
    return entry


def check_wheel(archive):
    index = archive.read(single(archive.namelist(), ".dist-info/RECORD")).decode()
    entries = set()
    for name, checksum, size in csv.reader(io.StringIO(index)):
        entries.add(name)
        if name.endswith(".dist-info/RECORD"):
            continue
        data = archive.read(name)
        fingerprint = base64.urlsafe_b64encode(hashlib.sha256(data).digest())
        require(checksum == "sha256=" + fingerprint.decode().rstrip("="), "wheel hash")
        require(len(data) == int(size), "wheel size")
    require(entries == set(archive.namelist()), "wheel index")
    require("logveil_sdk/py.typed" in entries, "type information")
    require("logveil_sdk/THIRD-PARTY.txt" in entries, "wheel notices")


def check_image(source, cli, arch):
    with tarfile.open(source) as container:
        (index,) = json.load(container.extractfile("manifest.json"))
        meta = json.load(container.extractfile(index["Config"]))
        require(meta["architecture"] == arch and meta["os"] == "linux", "image target")
        config = meta["config"]
        require(config["User"] == "65532:65532", "image user")
        require(config["Entrypoint"] == ["/logveil"], "image entrypoint")
        require(config["Cmd"] == ["redact", "--profile", "strict"], "image default")
        image = {}
        for name in index["Layers"]:
            with tarfile.open(fileobj=container.extractfile(name)) as layer:
                for member in layer:
                    if member.isfile():
                        image[member.name] = digest(layer.extractfile(member).read())
        with zipfile.ZipFile(cli) as z:
            expected = {
                name: digest(z.read(name))
                for name in z.namelist()
                if name == "logveil" or name.endswith(".json")
            }
            expected["licenses/PROVISIONAL-MIT"] = digest(z.read("LICENSE"))
            expected["licenses/THIRD-PARTY.txt"] = digest(z.read("THIRD-PARTY.txt"))
            require(image == expected, "image and CLI payloads")


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("directory", type=Path)
    parser.add_argument("--rehearsal", action="store_true")
    args = parser.parse_args()
    root = args.directory.resolve(strict=True)
    version = json.loads((root / "sbom.cdx.json").read_bytes())["metadata"][
        "component"
    ]["version"]
    manifest = root / "SHA256SUMS.txt"
    rows = manifest.read_text(encoding="utf8").splitlines()
    hashes = {}
    for row in rows:
        checksum, filename = row.split("  ")
        require(filename not in hashes, "duplicate manifest name")
        hashes[filename] = checksum
    files = {f.name for f in root.iterdir() if f != manifest}
    require(files == set(hashes), "manifest completeness")
    for name in files:
        file = root / name
        require(
            file.is_file() and not file.is_symlink() and file.resolve().parent == root,
            "file location",
        )
        with file.open("rb") as handle:
            require(
                hashlib.file_digest(handle, "sha256").hexdigest() == hashes[name], name
            )
    modules = []
    for file in sorted(root.iterdir()):
        if file.suffix in {".whl", ".zip", ".vsix"}:
            with zipfile.ZipFile(file) as z:
                names = z.namelist()
                require(len(set(names)) == len(names), "duplicate archive entries")
                require(
                    all(
                        not PurePosixPath(n).is_absolute()
                        and ".." not in PurePosixPath(n).parts
                        and "\\" not in n
                        for n in names
                    ),
                    "archive paths",
                )
                require(z.testzip() is None, "archive checksum")
                if file.suffix == ".whl":
                    check_wheel(z)
                    py_version = version.replace("-rc.", "rc")
                    metadata = (
                        z.read(single(names, ".dist-info/METADATA"))
                        .decode()
                        .splitlines()
                    )
                    require("Version: " + py_version in metadata, "wheel version")
                    require(
                        file.name.startswith("logveil_sdk-" + py_version + "-"),
                        "wheel identifier",
                    )
                if file.suffix == ".vsix":
                    extension = json.loads(z.read("extension/package.json"))
                    require(
                        extension["version"] == version
                        and extension["publisher"] == "rchefo",
                        "extension ID",
                    )
                if file.name == "logveil-java.zip":
                    for component in ("client", "spring-boot"):
                        require(
                            f"lib/logveil-{component}-{version}.jar" in names,
                            "Java artifact",
                        )
                if file.name == "logveil-source.zip":
                    for item in (
                        "package.json",
                        "packages/typescript/package.json",
                        "packages/wasm/package.json",
                        "extensions/vscode/package.json",
                    ):
                        require(
                            json.loads(z.read(item))["version"] == version,
                            "source version",
                        )
                if file.suffix == ".vsix" or file.name in {
                    "logveil-web.zip",
                    "logveil-action.zip",
                }:
                    modules.append(digest(z.read(single(names, ".wasm"))))
                    single(names, "THIRD-PARTY.txt")
        if file.suffix == ".tgz":
            with tarfile.open(file) as t:
                package = json.load(t.extractfile("package/package.json"))
                require(package["version"] == version, "npm version")
                require(package["private"] is True, "private package")
                require(t.getmember("package/THIRD-PARTY.txt").size > 0, "npm notices")
                if package["name"] == "@rchefo/logveil-wasm":
                    modules.append(
                        digest(t.extractfile(single(t.getnames(), ".wasm")).read())
                    )
                else:
                    require(package["name"] == "@rchefo/logveil", "npm scope")
                    platform = package["os"][0] + "-" + package["cpu"][0]
                    require(
                        file.name == "logveil-node-" + platform + ".tgz", "npm platform"
                    )
    require(len(modules) == 4 and len(set(modules)) == 1, "WebAssembly consistency")
    for cpu, suffix, arch in [("x64", "", "amd64"), ("arm64", "-arm64", "arm64")]:
        check_image(
            root / f"logveil-docker{suffix}.tar",
            root / f"logveil-cli-linux-{cpu}.zip",
            arch,
        )
    with zipfile.ZipFile(root / "logveil-source.zip") as src:
        paths = set(src.namelist())
        blocked = {
            ".local",
            ".git",
            "target",
            "dist",
            "node_modules",
            "delivery",
            ".env",
            "__pycache__",
        }
        require(
            all(not blocked.intersection(PurePosixPath(n).parts) for n in paths),
            "source exclusions",
        )
        require(
            "tests/cases.json" in paths
            and "Cargo.lock" in paths
            and "package-lock.json" in paths,
            "source contents",
        )
        require(
            src.read("docs/phase4/sbom.cdx.json")
            == (root / "sbom.cdx.json").read_bytes(),
            "SBOM",
        )
        if not args.rehearsal:
            with zipfile.ZipFile(root / "logveil-docs.zip") as docs:
                require("docs/phase4/REPORT.md" in docs.namelist(), "report")
                for path in docs.namelist():
                    require(
                        src.read(path) == docs.read(path), "documentation and source"
                    )
    check_paths.verify(root)
    print(
        f"Verified {len(files)} entries, archives, wheel indexes, two images and four identical WASM modules."
    )


if __name__ == "__main__":
    main()
