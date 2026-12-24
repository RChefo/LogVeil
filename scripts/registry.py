"""Select only signed prerelease files. Never rebuild in the publishing job."""

import argparse
import json
import re
import shutil
import subprocess
import tarfile
import tomllib
import zipfile
from email.parser import BytesParser
from pathlib import Path
from xml.etree import ElementTree

from check_bundle import check_wheel, digest, require

REPO = "RChefo/LogVeil"
CRATES = ("logveil-core", "logveil-config", "logveil-runtime", "logveil-cli")
WHEELS = (
    "manylinux_2_34_x86_64", "manylinux_2_34_aarch64",
    "macosx_10_12_x86_64", "macosx_11_0_arm64", "win_amd64", "win_arm64",
)


def versions(tag, revision):
    require(re.fullmatch(r"[a-f0-9]{40}", revision), "full commit ID")
    match = re.fullmatch(r"v(0|[1-9]\d*)\.(0|[1-9]\d*)\.0-rc\.([1-9]\d*)", tag, re.ASCII)
    require(match, "preview tag with numeric Marketplace mapping")
    return tag[1:], tag[1:].replace("-rc.", "rc"), ".".join(match.groups())


def inventory(tag, revision):
    rc, py, editor = versions(tag, revision)
    return {
        "npm": [f"rchefo-{n}-{rc}.tgz" for n in ("logveil", "logveil-wasm")],
        "pypi": [f"logveil_sdk-{py}-cp310-abi3-{platform}.whl" for platform in WHEELS],
        "crates": [f"{n}-{rc}.crate" for n in CRATES],
        "marketplace": [f"logveil-marketplace-{editor}.vsix"],
    }


def gh(route):
    return json.loads(subprocess.check_output(["gh", "api", f"repos/{REPO}/{route}"]))


def download(tag, revision, root, groups):
    release = gh("releases/tags/" + tag)
    require(release["prerelease"] and not release["draft"] and release["tag_name"] == tag,
            "public prerelease")
    require(gh("commits/" + tag)["sha"] == revision, "release commit")
    root.mkdir()
    files = ["revision.json", "SHA256SUMS.txt", "SHA256SUMS.sigstore.json",
             "provenance.sigstore.json", *sum(groups.values(), [])]
    patterns = [arg for name in files for arg in ("-p", name)]
    subprocess.run(["gh", "release", "download", tag, "-R", REPO, "-D", root, *patterns],
                   check=True)
    workflow = f"{REPO}/.github/workflows/provenance.yml"
    ref = "refs/tags/" + tag
    manifest = root / "SHA256SUMS.txt"
    subprocess.run([
        "cosign", "verify-blob", manifest, "--bundle", root / "SHA256SUMS.sigstore.json",
        "--certificate-identity", f"https://github.com/{workflow}@{ref}",
        "--certificate-oidc-issuer", "https://token.actions.githubusercontent.com",
    ], check=True)
    subprocess.run([
        "gh", "attestation", "verify", manifest, "--repo", REPO,
        "--bundle", root / "provenance.sigstore.json", "--source-digest", revision,
        "--source-ref", ref, "--deny-self-hosted-runners", "--signer-workflow", workflow,
    ], check=True)


def validate(root, tag, revision, groups):
    checksums = {}
    for line in (root / "SHA256SUMS.txt").read_text("ascii").splitlines():
        entry = re.fullmatch(r"([a-f0-9]{64})  ([a-zA-Z0-9][a-zA-Z0-9_.-]*)", line)
        require(entry and entry[2] not in checksums, "unique manifest entries")
        checksums[entry[2]] = entry[1]
    for name in ["revision.json", *sum(groups.values(), [])]:
        file = root / name
        require(not file.is_symlink() and digest(file.read_bytes()) == checksums[name], name)
    version, py, editor = versions(tag, revision)
    info = json.loads((root / "revision.json").read_bytes())
    require(info["source"] == revision and info["version"] == version, "release record")
    for name in groups["npm"]:
        with tarfile.open(root / name) as package:
            data = json.load(package.extractfile("package/package.json"))
            require(data["name"] == "@" + name.removesuffix(f"-{version}.tgz").replace("-", "/", 1)
                    and data["version"] == version and not data.get("private")
                    and data["publishConfig"] == {"access": "public", "tag": "next"},
                    "scoped npm preview")
    for name in groups["pypi"]:
        with zipfile.ZipFile(root / name) as z:
            check_wheel(z)
            metadata = BytesParser().parsebytes(z.read(f"logveil_sdk-{py}.dist-info/METADATA"))
            require(metadata["Name"] == "logveil-sdk" and metadata["Version"] == py, name)
    for crate, name in zip(CRATES, groups["crates"], strict=True):
        with tarfile.open(root / name) as t:
            pkg = tomllib.load(t.extractfile(f"{Path(name).stem}/Cargo.toml"))["package"]
            require(pkg["name"] == crate and pkg["version"] == version and pkg["publish"]
                    and pkg["repository"] == f"https://github.com/{REPO}", name)
    with zipfile.ZipFile(root / groups["marketplace"][0]) as z:
        data = json.loads(z.read("extension/package.json"))
        require((data["name"], data["publisher"], data["version"]) ==
                ("logveil", "rchefo", editor), "Marketplace identity")
        xml = ElementTree.fromstring(z.read("extension.vsixmanifest"))
        identity = xml.find(".//{*}Identity")
        require(identity is not None and identity.get("Version") == editor
                and identity.get("Publisher") == "rchefo" and identity.get("Id") == "logveil"
                and xml.find(".//{*}Property[@Id='Microsoft.VisualStudio.Code.PreRelease']"
                             "[@Value='true']") is not None, "Marketplace prerelease")
    print("Verified signed inventory metadata for", tag, revision)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("tag")
    parser.add_argument("revision")
    args = parser.parse_args()
    packages = inventory(args.tag, args.revision)
    folder = Path("verified")
    download(args.tag, args.revision, folder, packages)
    validate(folder, args.tag, args.revision, packages)
    for channel, names in packages.items():
        destination = Path("dist") / channel
        destination.mkdir(parents=True)
        for filename in names:
            shutil.copyfile(folder / filename, destination / filename)
