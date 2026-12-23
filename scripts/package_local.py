"""Assemble local Phase 4 candidates from previously built files. No registry access."""

import argparse
import hashlib
import json
import shutil
import subprocess
import tempfile
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

from release_metadata import copy_wheel

root = Path(__file__).resolve().parents[1]
if Path.cwd() != root:
    raise SystemExit("Run at the repository root")
version = json.loads(Path("package.json").read_bytes())["version"]
parser = argparse.ArgumentParser()
parser.add_argument("--out", type=Path, default=Path("delivery/phase4") / version)
parser.add_argument("--images", type=Path, default=Path(".local/phase4"))
parser.add_argument(
    "--rehearse",
    action="store_true",
    help="Omit live evidence during active measurements",
)
args = parser.parse_args()
out = args.out.resolve()
if not any(
    out.is_relative_to(root / base) for base in ("delivery", "target", ".local")
):
    raise SystemExit("Choose a new build directory in delivery, target or .local")
out.mkdir(parents=True, exist_ok=False)


def digest(path):
    with path.open("rb") as fp:
        return hashlib.file_digest(fp, "sha256").hexdigest()


def write_archive(filename, items):
    with ZipFile(out / filename, "x", compression=ZIP_DEFLATED, compresslevel=7) as z:
        for name, source in sorted(items.items()):
            if isinstance(source, bytes):
                data = source
            else:
                source = Path(source)
                if source.is_symlink() or not source.resolve().is_relative_to(root):
                    raise ValueError("Unexpected source path")
                data = source.read_bytes()
            info = ZipInfo(name)
            info.create_system = 3
            info.compress_type = ZIP_DEFLATED
            mode = 0o755 if name == "logveil" or name.endswith(".sh") else 0o644
            info.external_attr = (0o100000 | mode) << 16
            z.writestr(info, data)
    print(filename, flush=True)


def notices(target, package):
    expr = (
        "import {notices} from './scripts/notices.mjs';process.stdout.write(notices(false,false,false,undefined,"
        + json.dumps(target)
        + ","
        + json.dumps(package)
        + "))"
    )
    return subprocess.check_output(["node", "--input-type=module", "-e", expr])


def pack(folder, name):
    npm = shutil.which("npm")
    subprocess.run(
        [
            npm,
            "pack",
            "--offline",
            "--ignore-scripts",
            "--pack-destination",
            str(out),
            "--silent",
        ],
        check=True,
        cwd=folder,
    )
    npmfile = out / name
    if not npmfile.exists():
        raise RuntimeError("Missing package")


def from_tree(folder):
    folder = Path(folder)
    return {
        p.relative_to(folder).as_posix(): p
        for p in folder.rglob("*")
        if p.is_file() and not set(p.parts) & {"__pycache__", "node_modules", "target"}
    }


sources = [
    Path(f.decode())
    for f in subprocess.check_output(
        ["git", "ls-files", "--cached", "--others", "--exclude-standard", "-z"]
    ).split(b"\0")
    if f
]
if any(
    set(path.parts)
    & {
        ".git",
        ".local",
        "delivery",
        "target",
        "node_modules",
        "dist",
        ".env",
        "__pycache__",
    }
    for path in sources
):
    raise RuntimeError("Unexpected build output in sources")
if args.rehearse:
    write_archive(
        "logveil-source.zip",
        {
            p.as_posix(): p
            for p in sources
            if p.name not in {"soak.jsonl", "soak-rc2.jsonl"}
        },
    )
else:
    for name in ("soak", "soak-rc2"):
        summary = json.loads(
            Path("benchmarks/phase3", name + ".jsonl").read_text().splitlines()[-1]
        )
        if (
            not summary.get("complete")
            or summary["elapsed"] < 7200
            or summary["errors"]
        ):
            raise RuntimeError("Incomplete stability evidence")
    for run, clients, seconds in [
        ("sustained", ("go", "java", "runtime"), 1800),
        ("remapped", ("go", "java"), 300),
        ("final", ("go", "java"), 300),
    ]:
        for client in clients:
            stats = json.loads(
                Path("benchmarks/phase4", run, client + ".json").read_bytes()
            )
            if not (
                stats["complete"]
                and stats["worker_exit"]
                and stats["verified_records"] > 0
                and stats["elapsed_ms"] >= seconds * 1000
            ):
                raise RuntimeError("Incomplete sustained test")
            if (
                run == "final"
                and client == "java"
                and stats["binary_sha256"]
                != digest(
                    Path(
                        "integrations/java/client/target",
                        f"logveil-client-{version}.jar",
                    )
                )
            ):
                raise RuntimeError("Client JAR differs from the final validation")
            if run in ("remapped", "final") and stats["cli_sha256"] != digest(
                Path("target/release/logveil.exe")
            ):
                raise RuntimeError("CLI differs from the sustained test")
    write_archive("logveil-source.zip", {p.as_posix(): p for p in sources})
    write_archive(
        "logveil-docs.zip",
        {
            p.as_posix(): p
            for p in sources
            if p.parts[0] in ("docs", "benchmarks", "presets")
            or p.suffix == ".md"
            or p.name == "LICENSE"
        },
    )

for system, cpu, arch in (
    ("win32", "x64", "x86_64"),
    ("linux", "x64", "x86_64"),
    ("linux", "arm64", "aarch64"),
):
    windows = system == "win32"
    platform = system + "-" + cpu
    target = arch + ("-pc-windows-msvc" if windows else "-unknown-linux-musl")
    libtarget = target if windows else arch + "-unknown-linux-gnu"
    exe = "logveil.exe" if windows else "logveil"
    cli = (
        Path("target/release/logveil.exe")
        if windows
        else Path("target", target, "release/logveil")
    )
    expected = next(
        v
        for v in json.loads(Path("docs/phase4/cli-builds.json").read_bytes())
        if v["target"] == target
    )
    if digest(cli) != expected["sha256"]:
        raise RuntimeError("CLI changed since verification")
    write_archive(
        "logveil-cli-" + platform + ".zip",
        {
            exe: cli,
            "LICENSE": "LICENSE",
            "THIRD-PARTY.txt": notices(target, "logveil-cli"),
            "events.ndjson": "examples/events.ndjson",
            "logveil.toml": "examples/logveil.toml",
            "SECURITY.md": "SECURITY.md",
            **{"presets/" + k: v for k, v in from_tree("presets").items()},
        },
    )
    with tempfile.TemporaryDirectory() as work:
        folder = Path(work)
        shutil.copytree("packages/typescript/dist", folder / "dist")
        if not windows:
            shutil.copy(
                Path("target", libtarget, "release/liblogveil_node.so"),
                folder / "dist/logveil.node",
            )
        meta = json.loads(Path("packages/typescript/package.json").read_bytes())
        meta.update(os=[system], cpu=[cpu])
        if not windows:
            meta["libc"] = ["glibc"]
        (folder / "package.json").write_text(json.dumps(meta, indent=2))
        (folder / "THIRD-PARTY.txt").write_bytes(notices(libtarget, "logveil-node"))
        shutil.copy("LICENSE", folder)
        default = "rchefo-logveil-" + version + ".tgz"
        pack(folder, default)
        (out / default).rename(out / ("logveil-node-" + platform + ".tgz"))
    tag = "win_amd64" if windows else "linux_" + arch
    (wheel,) = Path("target/phase4/win" if windows else "target/phase4/linux").glob(
        "logveil_sdk-" + version.replace("-rc.", "rc") + "-cp310-abi3-" + tag + ".whl"
    )
    with ZipFile(wheel) as z:
        if "logveil_sdk/THIRD-PARTY.txt" not in z.namelist() or not any(
            "cyclonedx" in i or ".cdx." in i for i in z.namelist()
        ):
            raise ValueError("Check wheel dependency metadata")
        if windows and not args.rehearse:
            (native,) = [n for n in z.namelist() if n.endswith(".pyd")]
            checked = json.loads(Path("docs/phase4/python.json").read_bytes())
            if (
                not checked["passed"]
                or hashlib.sha256(z.read(native)).hexdigest()
                != checked["native_sha256"]
            ):
                raise ValueError("Native module differs from the tested Python build")
    copy_wheel(wheel, out / wheel.name)
pack(Path("packages/wasm"), "rchefo-logveil-wasm-" + version + ".tgz")
for name in ("action", "go", "opentelemetry", "docker", "java"):
    items = from_tree("integrations/" + name)
    items["LICENSE"] = "LICENSE"
    if name == "java":
        for sub in ("client", "spring"):
            (jar,) = Path("integrations/java", sub, "target").glob(
                "logveil-*" + version + ".jar"
            )
            items["lib/" + jar.name] = jar
    if name in ("java", "opentelemetry"):
        items["optional-notices.txt"] = "docs/phase4/optional-notices.txt"
    write_archive("logveil-" + name + ".zip", items)
for name in ("logveil-docker.tar", "logveil-docker-arm64.tar"):
    shutil.copy(args.images / name, out)
shutil.copy("target/logveil.vsix", out / ("logveil-" + version + ".vsix"))
write_archive("logveil-web.zip", {**from_tree("apps/web/dist"), "LICENSE": "LICENSE"})
for f in ("sbom.cdx.json", "dependencies.csv", "optional-notices.txt", "INSTALL.md"):
    shutil.copy(Path("docs/phase4", f), out)
shutil.copy("LICENSE", out / "LICENSE.provisional")
files = sorted(out.iterdir())
(out / "SHA256SUMS.txt").write_text(
    "".join(digest(f) + "  " + f.name + "\n" for f in files),
    encoding="utf8",
    newline="\n",
)
print(len(files), "files listed in the local manifest")
