"""Stage the installed VSIX, built site, action and WASM from one fresh build."""

import hashlib
import json
import shutil
import subprocess
import tarfile
import tempfile
import zipfile
from pathlib import Path

from check_paths import check


def pack(root, destination):
    with zipfile.ZipFile(destination, "x", zipfile.ZIP_DEFLATED) as archive:
        for path in sorted(Path(root).rglob("*")):
            if path.is_file():
                if path.is_symlink() or "node_modules" in path.parts:
                    raise ValueError("Unexpected browser build input")
                archive.write(path, path.relative_to(root))
        if "LICENSE" not in archive.namelist():
            archive.write("LICENSE")


def stage():
    out = Path("target/browser").resolve()
    out.mkdir(parents=True)
    version = json.loads(Path("package.json").read_bytes())["version"]
    pack("apps/web/dist", out / "logveil-web.zip")
    pack("integrations/action", out / "logveil-action.zip")
    shutil.copyfile("target/logveil.vsix", out / f"logveil-{version}.vsix")
    marketplace = Path("target/logveil-marketplace-0.1.4.vsix")
    shutil.copyfile(marketplace, out / marketplace.name)
    with tempfile.TemporaryDirectory() as tmp:
        stage = Path(tmp)
        meta = json.loads(Path("packages/wasm/package.json").read_bytes())
        if meta.pop("private") is not True or meta["publishConfig"]["tag"] != "next":
            raise ValueError("Unexpected registry configuration")
        (stage / "package.json").write_text(json.dumps(meta, indent=2) + "\n")
        for name in ("THIRD-PARTY.txt", "LICENSE"):
            shutil.copyfile(Path("packages/wasm", name), stage / name)
        shutil.copytree("packages/wasm/engine", stage / "engine")
        subprocess.run(
            [shutil.which("npm"), "pack", "--offline", "--ignore-scripts", "--pack-destination", out],
            check=True, cwd=stage,
        )
    expected = Path("packages/wasm/engine/logveil_bg.wasm").read_bytes()
    checksums = []
    files = sorted(out.iterdir())
    if len(files) != 5:
        raise ValueError("Unexpected number of browser artifacts")
    for path in files:
        data = path.read_bytes()
        check(path.name, data)
        if path.suffix == ".tgz":
            with tarfile.open(path) as archive:
                (name,) = (n for n in archive.getnames() if n.endswith(".wasm"))
                module = archive.extractfile(name).read()
                meta = json.load(archive.extractfile("package/package.json"))
                if meta["version"] != version or meta["name"] != "@rchefo/logveil-wasm":
                    raise ValueError("Incorrect WASM package metadata")
        else:
            with zipfile.ZipFile(path) as archive:
                names = archive.namelist()
                (name,) = (n for n in names if n.endswith(".wasm"))
                module = archive.read(name)
                if path.suffix == ".vsix":
                    meta = json.loads(archive.read("extension/package.json"))
                    market = path.name == marketplace.name
                    if market and b'Code.PreRelease" Value="true"' not in archive.read("extension.vsixmanifest"):
                        raise ValueError("Marketplace prerelease flag required")
                    if meta["version"] != ("0.1.4" if market else version) or meta["publisher"] != "rchefo":
                        raise ValueError("Incorrect extension metadata")
                if not any(n.endswith("THIRD-PARTY.txt") for n in names):
                    raise ValueError("Missing dependency notices")
        if module != expected:
            raise ValueError("Inconsistent browser module")
        checksums.append(f"{hashlib.sha256(data).hexdigest()}  {path.name}\n")
    (out / "SHA256SUMS").write_text("".join(checksums), newline="\n")
    print("Five matching WebAssembly payloads", hashlib.sha256(expected).hexdigest())


if __name__ == "__main__":
    stage()
