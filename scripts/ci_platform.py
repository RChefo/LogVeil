"""Reject mismatches between the requested hosted runner and installed runtimes."""

import json
import os
import platform
import re
import subprocess
from pathlib import Path


def output(*command):
    return subprocess.check_output(
        command, encoding="utf8", stderr=subprocess.STDOUT
    ).strip()


def normalize(value):
    return {
        "x86_64": "X64",
        "amd64": "X64",
        "x64": "X64",
        "arm64": "ARM64",
        "aarch64": "ARM64",
    }[value.lower()]


def main():
    label = os.environ["EXPECTED_RUNNER"]
    systems = {
        "ubuntu": "Linux",
        "macos": "Darwin",
        "xcode": "Darwin",
        "windows": "Windows",
    }
    osname = systems[label.split("-")[0]]
    arm = label.endswith("-arm") or label in (
        "macos-15",
        "macos-26",
        "macos-latest",
        "xcode-27",
    )
    expected = "ARM64" if arm else "X64"
    host = re.search(r"host: (\S+)", output("rustc", "-vV"))[1]
    runtimes = {
        "runner": os.environ["RUNNER_ARCH"],
        "python": platform.machine(),
        "rust": host.split("-")[0],
        "node": output("node", "-p", "process.arch"),
    }
    if os.environ.get("CHECK_CLIENT_ARCH") == "1":
        runtimes["go"] = output("go", "env", "GOHOSTARCH")
        runtimes["go_target"] = output("go", "env", "GOARCH")
        runtimes["java"] = re.search(
            r"os.arch = (\S+)", output("java", "-XshowSettings:properties", "-version")
        )[1]
    if osname == "Darwin":
        if (
            output("xcrun", "--sdk", "macosx", "--show-sdk-path")
            != os.environ["SDKROOT"]
        ):
            raise SystemExit("Apple SDK resolution mismatch")
        # Apple reports 1 for Intel code translated by Rosetta 2.
        if output("sysctl", "-in", "sysctl.proc_translated") == "1":
            raise SystemExit("Unexpected Rosetta execution")
    evidence = {
        "label": label,
        "system": platform.system(),
        "target": host,
        "architectures": runtimes,
        "os_release": platform.release(),
    }
    print(json.dumps(evidence))
    dest = Path("target/validation")
    dest.mkdir(parents=True, exist_ok=True)
    (dest / "platform.json").write_text(json.dumps(evidence, indent=2) + "\n")
    if platform.system() != osname or any(
        normalize(v) != expected for v in runtimes.values()
    ):
        raise SystemExit("Architecture mismatch")
    # Keep panic locations in packaged Rust libraries free of checkout and
    # registry paths. Set this before any native or WebAssembly build.
    if os.getenv("GITHUB_ACTIONS") == "true":
        prefixes = {
            Path.cwd(): "/source",
            Path(os.environ.get("CARGO_HOME", Path.home() / ".cargo")): "/cargo",
            Path(output("rustc", "--print", "sysroot")): "/toolchain",
            Path.home(): "/builder",
        }
        flags = [
            f"--remap-path-prefix={path}={dest}" for path, dest in prefixes.items()
        ]
        with Path(os.environ["GITHUB_ENV"]).open("a", encoding="utf8") as env:
            env.write("CARGO_ENCODED_RUSTFLAGS=" + "\x1f".join(flags) + "\n")


if __name__ == "__main__":
    main()
