"""Windows x64 supplementary LLVM coverage of Node and Python binding crates."""

import json
import os
import shutil
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
if sys.platform != "win32":
    raise SystemExit("This DLL probe targets Windows x64")
sysroot = Path(
    subprocess.check_output(["rustc", "--print", "sysroot"], text=True).strip()
)
llvm = sysroot / "lib/rustlib/x86_64-pc-windows-msvc/bin"
build = root / "target/coverage-ffi"
env = dict(
    os.environ,
    CARGO_TARGET_DIR=str(build),
    PYO3_PYTHON=sys.executable,
    PYO3_BUILD_EXTENSION_MODULE="1",
)
out = {}
for lang, lib in [("node", "logveil_node"), ("python", "_native")]:
    pkg = "logveil-" + lang
    subprocess.run(
        [
            "cargo",
            "rustc",
            "--locked",
            "-p",
            pkg,
            "--lib",
            "--",
            "-C",
            "instrument-coverage",
        ],
        env=env,
        cwd=root,
        check=True,
    )
    dll = build / "debug" / (lib + ".dll")
    with TemporaryDirectory() as folder:
        tmp = Path(folder)
        run_env = dict(env, LLVM_PROFILE_FILE=str(tmp / "run-%p-%m.profraw"))
        if lang == "node":
            sdk = tmp / "node_modules/@rchefo/logveil"
            (sdk / "dist").mkdir(parents=True)
            for f in ("package.json", "dist/index.js"):
                shutil.copy(root / "packages/typescript" / f, sdk / f)
            shutil.copy(dll, sdk / "dist/logveil.node")
            shutil.copytree(root / "tests", tmp / "tests")
            shutil.copytree(root / "apps/web/src/engine", tmp / "apps/web/src/engine")
            subprocess.run(
                ["node", "--test", "tests/sdk.test.mjs", "tests/bridge.test.mjs"],
                cwd=tmp,
                check=True,
                env=run_env,
            )
        else:
            shutil.copytree(root / "packages/python/src", tmp / "src")
            shutil.copy(dll, tmp / "src/logveil_sdk/_native.pyd")
            run_env["PYTHONPATH"] = str(tmp / "src")
            subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "unittest",
                    "discover",
                    "-s",
                    root / "packages/python",
                ],
                cwd=tmp,
                env=run_env,
                check=True,
            )
        profiles = list(tmp.glob("*.profraw"))
        if not profiles:
            raise RuntimeError("No binding coverage data")
        merged = tmp / "all.profdata"
        subprocess.run(
            [llvm / "llvm-profdata", "merge", "-sparse", *profiles, "-o", merged],
            check=True,
        )
        report = json.loads(
            subprocess.check_output(
                [
                    llvm / "llvm-cov",
                    "export",
                    dll,
                    "--summary-only",
                    "-instr-profile",
                    merged,
                ]
            )
        )
        matches = [
            f
            for f in report["data"][0]["files"]
            if Path(f["filename"]).as_posix().endswith(f"{pkg}/src/lib.rs")
        ]
        (entry,) = matches
        out[pkg] = entry["summary"]["lines"]
        print(pkg, out[pkg])
(root / "docs/phase4/binding-coverage.json").write_text(
    json.dumps(out, indent=2) + "\n"
)
