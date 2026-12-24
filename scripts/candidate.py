"""Verify the staged native CLI and addon. Emit inventory and unsigned build evidence."""

import hashlib
import json
import os
import re
import subprocess
import tarfile
from pathlib import Path

from check_paths import check


def run(*cmd):
    return subprocess.check_output(cmd, encoding="utf8").strip()


def sha(data):
    return hashlib.sha256(data).hexdigest()


def main():
    version = json.loads(Path("package.json").read_bytes())["version"]
    host = re.search(r"host: (\S+)", run("rustc", "-vV"))[1]
    target = Path(os.environ.get("CARGO_TARGET_DIR", "target"))
    platform = run("node", "-p", "process.platform+'-'+process.arch")
    stem = f"logveil-{version}-{platform}"
    archive = max(
        (target / "candidates").glob(f"build-*/{stem}.tar.gz"),
        key=lambda p: p.stat().st_mtime_ns,
    )
    raw = archive.read_bytes()
    digest = sha(raw)
    if Path(str(archive) + ".sha256").read_text().split() != [digest, archive.name]:
        raise ValueError("Invalid staged digest")
    check(archive.name, raw)
    executable = "logveil.exe" if os.name == "nt" else "logveil"
    with tarfile.open(archive, "r:gz") as bundle:
        names = set()
        for member in bundle.getmembers():
            name = member.name
            if name in names or not (member.isfile() or member.isdir()):
                raise ValueError("Unexpected entry in native candidate")
            names.add(name)
            if not (name == stem or name.startswith(stem + "/")):
                raise ValueError("Unexpected archive root")
        for path, original in [
            (executable, target / "release" / executable),
            ("sdk/dist/logveil.node", Path("packages/typescript/dist/logveil.node")),
        ]:
            if sha(bundle.extractfile(f"{stem}/{path}").read()) != sha(
                original.read_bytes()
            ):
                raise ValueError("Packaged binary does not match build")
        package = json.load(bundle.extractfile(f"{stem}/sdk/package.json"))
        if package["version"] != version or not package["private"]:
            raise ValueError("Unexpected SDK manifest")
        if not bundle.getmember(f"{stem}/THIRD-PARTY.txt").size:
            raise ValueError("Empty dependency notices")
    metadata = json.loads(
        run(
            "cargo",
            "metadata",
            "--locked",
            "--format-version",
            "1",
            "--filter-platform",
            host,
        )
    )
    deps = run(
        "cargo",
        "tree",
        "--locked",
        "-p",
        "logveil-cli",
        "-p",
        "logveil-node",
        "--target",
        host,
        "--edges",
        "normal",
        "--prefix",
        "none",
        "--no-dedupe",
    )
    selected = {tuple(line.split()[:2]) for line in deps.splitlines() if line.strip()}
    components = []
    for pkg in sorted(metadata["packages"], key=lambda p: (p["name"], p["version"])):
        name, ver = pkg["name"], pkg["version"]
        if (name, "v" + ver) not in selected:
            continue
        if not pkg["source"] and ver != version:
            raise ValueError("Workspace version mismatch")
        component = {
            "type": "library",
            "name": name,
            "version": ver,
            "purl": f"pkg:cargo/{name}@{ver}",
        }
        if pkg["license"]:
            component["licenses"] = [{"license": {"name": pkg["license"]}}]
        components.append(component)
    if len(components) != len(selected):
        raise ValueError("Dependency inventory mismatch")
    out = target / "validation"
    out.mkdir(parents=True, exist_ok=True)

    def write(name, obj):
        data = (json.dumps(obj, indent=2, sort_keys=True) + "\n").encode()
        check(name, data)
        (out / name).write_bytes(data)
        return sha(data)

    sbom = write(
        "native.cdx.json",
        {
            "bomFormat": "CycloneDX",
            "specVersion": "1.6",
            "version": 1,
            "metadata": {
                "component": {
                    "type": "application",
                    "name": "LogVeil",
                    "version": version,
                }
            },
            "components": components,
        },
    )
    evidence = {
        "signed": False,
        "subject": archive.name,
        "sha256": digest,
        "native_cdx_sha256": sbom,
        "target": host,
        "source": run("git", "rev-parse", "HEAD"),
        "modified": bool(run("git", "status", "--porcelain")),
        "workflow": os.getenv("GITHUB_WORKFLOW_REF"),
        "run_id": os.getenv("GITHUB_RUN_ID"),
        "attempt": os.getenv("GITHUB_RUN_ATTEMPT"),
        "rustc": run("rustc", "--version"),
        "node": run("node", "-v"),
        "locks": {
            p: sha(Path(p).read_bytes()) for p in ("Cargo.lock", "package-lock.json")
        },
    }
    if os.getenv("GITHUB_ACTIONS") and evidence["source"] != os.getenv("GITHUB_SHA"):
        raise ValueError("Unexpected workflow revision")
    if os.getenv("LOGVEIL_REQUIRE_CLEAN") == "1" and evidence["modified"]:
        raise ValueError("Candidate inputs differ from the checked-out revision")
    write("build.json", evidence)
    (out / "SHA256SUMS").write_text(
        f"{digest}  {archive.name}\n{sbom}  native.cdx.json\n"
        f"{sha((out / 'build.json').read_bytes())}  build.json\n",
        encoding="utf8",
        newline="\n",
    )
    print(
        "Verified native archive and",
        len(components),
        "runtime Rust components",
        digest,
    )


if __name__ == "__main__":
    main()
