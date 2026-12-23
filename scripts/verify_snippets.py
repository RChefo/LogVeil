"""Execute public quick starts using local builds and throwaway output paths."""

import json
import os
import re
import subprocess
import sys
from pathlib import Path
from tempfile import TemporaryDirectory

root = Path(__file__).resolve().parents[1]
cli = root / "target/release" / ("logveil.exe" if os.name == "nt" else "logveil")


def blocks(doc, language):
    text = (root / doc).read_text(encoding="utf-8")
    return re.findall(
        r"^```" + language + r"\n(.*?)^```", text, re.MULTILINE | re.DOTALL
    )


def run(*cmd, cwd=root):
    return subprocess.run(
        cmd, cwd=cwd, capture_output=True, check=True, text=True, encoding="utf-8"
    ).stdout


with TemporaryDirectory(dir=root / "target") as work:
    tmp = Path(work)
    before, after = map(json.loads, blocks("README.md", "json"))
    raw = json.dumps(before)
    output = subprocess.run(
        [cli, "redact", "--format", "json"],
        input=raw,
        text=True,
        capture_output=True,
        check=True,
    )
    assert json.loads(output.stdout) == after
    run(cli, "init", cwd=tmp)
    run(cli, "validate-config", cwd=tmp)
    (tmp / "policy.toml").write_text(blocks("README.md", "toml")[0])
    run(cli, "validate-config", "-c", "policy.toml", cwd=tmp)
    for ext in ("toml", "json"):
        run(
            cli,
            "redact",
            root / "examples/events.ndjson",
            "-c",
            root / ("examples/logveil." + ext),
            "--output",
            tmp / ext,
        )
    assert (tmp / "json").read_bytes() == (tmp / "toml").read_bytes()
    assert b"DEMO" not in (tmp / "json").read_bytes()
    print("JSON, policies and CLI OK")
    for doc in (
        "README.md",
        "docs/api.md",
        "docs/python.md",
        "docs/integrations.md",
        "docs/runtime.md",
    ):
        for code in blocks(doc, "python"):
            run(sys.executable, "-I", "-c", code)
            print(doc, "Python OK")
        for code in blocks(doc, "rust"):
            (tmp / "src").mkdir(exist_ok=True)
            (tmp / "Cargo.toml").write_text(
                '[workspace]\n[package]\nname="quick-start"\nversion="0.0.0"\nedition="2024"\npublish=false\n[dependencies]\nlogveil-core={path="../../crates/logveil-core"}\n'
            )
            if doc == "docs/runtime.md":
                with (tmp / "Cargo.toml").open("a") as manifest:
                    manifest.write(
                        'logveil-runtime={path="../../crates/logveil-runtime"}\ntokio={version="1",features=["rt","macros"]}\n'
                    )
                code += '\n#[tokio::main(flavor="current_thread")]\nasync fn main(){process().await.unwrap()}'
            if "fn main(" not in code:
                code += r"""
fn main() {
    assert_eq!(event(br#"{"internal_id":"DEMO"}"#).unwrap(),r#"{"internal_id":"[REDACTED]"}"#);
}"""
            (tmp / "src/main.rs").write_text(code)
            run(
                "cargo",
                "run",
                "--offline",
                "--target-dir",
                root / "target/samples",
                cwd=tmp,
            )
            print(doc, "Rust OK")
        for code in blocks(doc, "ts"):
            (tmp / "main.mts").write_text(code)
            run(
                "node",
                root / "node_modules/typescript/bin/tsc",
                "--module",
                "NodeNext",
                "--strict",
                "--target",
                "es2022",
                "main.mts",
                cwd=tmp,
            )
            run("node", "main.mjs", cwd=tmp)
            print(doc, "TypeScript OK")
