"""List resolved external dependency licenses, including development and platform edges."""

import csv
import json
import subprocess
from collections import Counter, defaultdict
from pathlib import Path

root = Path(__file__).resolve().parents[1]
examples = root / "examples/standalone"
records = defaultdict(set)
for folder in [
    root,
    root / "tools/wasm-build",
    root / "benchmarks/probe",
    root / "benchmarks/default-consumer",
    examples / "rust",
    examples / "tracing",
]:
    manifest = folder / "Cargo.toml"
    meta = json.loads(
        subprocess.check_output(
            [
                "cargo",
                "metadata",
                "--locked",
                "--format-version",
                "1",
                "--manifest-path",
                manifest,
            ]
        )
    )
    for pkg in meta["packages"]:
        if pkg["source"]:
            records[
                ("cargo", pkg["name"], pkg["version"], pkg["license"] or "REVIEW")
            ].add(str(folder.relative_to(root).as_posix()))
for path in [
    root / "package-lock.json",
    root / "extensions/vscode/package-lock.json",
    root / "examples/integrations/package-lock.json",
    *examples.glob("*/package-lock.json"),
]:
    for name, pkg in json.loads(path.read_bytes())["packages"].items():
        if "node_modules/" not in name or pkg.get("link"):
            continue
        dep = pkg.get("name", name.rsplit("node_modules/", 1)[1])
        records[("npm", dep, pkg["version"], pkg.get("license") or "REVIEW")].add(
            path.parent.relative_to(root).as_posix()
        )
audit = root / "target/audit"
audit.mkdir(parents=True, exist_ok=True)
with (audit / "dependencies.csv").open("w", encoding="utf8", newline="") as fp:
    out = csv.writer(fp)
    out.writerow(["ecosystem", "name", "version", "declared_license", "manifests"])
    for key, contexts in sorted(records.items()):
        out.writerow([*key, " | ".join(sorted(contexts))])
for manager in ["cargo", "npm"]:
    selected = [row for row in records if row[0] == manager]
    print(manager, len(selected), Counter(row[-1] for row in selected))
print("Needs review", [row for row in records if row[-1] == "REVIEW"])
