"""Check local Markdown links, recorded measurements and workflow syntax."""

import json
import re
from pathlib import Path

import yaml

root = Path(__file__).resolve().parents[1]
docs = [
    *root.glob("*.md"),
    *(root / "docs").rglob("*.md"),
    root / "examples/standalone/README.md",
    *(root / "integrations").glob("*/README.md"),
    root / "extensions/vscode/README.md",
    root / "presets/README.md",
]
for doc in docs:
    text = doc.read_text(encoding="utf8")
    for target in re.findall(r"\]\(([^)]+)\)|(?:src|href)=\"([^\"]+)\"", text):
        href = next(s for s in target if s).split("#")[0]
        if href and not href.startswith("https://"):
            assert (doc.parent / href).exists(), (doc, href)
phase = root / "docs/phase2"
for page in phase.glob("*.html"):
    html = page.read_text(encoding="utf8")
    ids = re.findall(r' id="([^"]+)"', html)
    assert len(ids) == len(set(ids)), page
    for link in re.findall(r'(?:href|src)="([^"]+)"', html):
        if link.startswith("#"):
            assert link[1:] in ids, (page, link)
        elif not link.startswith("https://"):
            assert (phase / link.split("#")[0]).exists(), (page, link)

for path in (root / ".github").rglob("*.yml"):
    data = yaml.load(path.read_text(encoding="utf8"), Loader=yaml.BaseLoader)
    if path.parent.name == "workflows":
        assert data["permissions"] == {"contents": "read"}
        assert "on" in data
        for job in data["jobs"].values():
            for step in job["steps"]:
                if "uses" in step:
                    if step["uses"] == "./integrations/action":
                        assert (root / "integrations/action/action.yml").is_file()
                    else:
                        assert re.search(r"@[0-9a-f]{40}$", step["uses"])
for path in [
    *(root / "benchmarks").glob("*.jsonl"),
    *(root / "benchmarks/phase2").glob("*.jsonl"),
    *(root / "benchmarks/phase4").rglob("*.jsonl"),
    *(root / "benchmarks/phase5").rglob("*.jsonl"),
    *(root / "docs/phase4").glob("*.jsonl"),
    *(root / "benchmarks/phase3").rglob("*.jsonl"),
    *(root / "docs/phase2").glob("checks-*.jsonl"),
]:
    for line in path.read_text(encoding="utf8").splitlines():
        assert isinstance(json.loads(line), dict)
print(
    f"Verified {len(docs)} documents, workflow syntax, action pins and JSONL samples."
)
