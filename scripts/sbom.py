"""Emit a local review SBOM. Requires inventory.py, the Python otel extra and Maven dependency:tree JSON."""

import argparse
import csv
import hashlib
import json
import xml.etree.ElementTree as ET
from importlib import metadata
from pathlib import Path
from urllib.parse import quote
from zipfile import ZipFile

parser = argparse.ArgumentParser()
parser.add_argument("--m2", type=Path, default=Path.home() / ".m2/repository")
parser.add_argument(
    "--schema", type=Path, help="Directory of local CycloneDX 1.6 JSON schemas"
)
args = parser.parse_args()
root = Path(__file__).resolve().parents[1]
audit = root / "target/audit"
components = {}
notices = []


def add(ecosystem, name, version, license, origin, group="", digest=None):
    path = (quote(group) + "/" if group else "") + quote(name)
    ref = f"pkg:{ecosystem}/{path}@{quote(version)}"
    c = {
        "bom-ref": ref,
        "type": "library",
        "name": name,
        "version": version,
        "purl": ref,
        "licenses": [{"license": {"name": license}}],
        "properties": [{"name": "logveil:source", "value": origin}],
    }
    if group:
        c["group"] = group
    if digest:
        c["hashes"] = [{"alg": "SHA-256", "content": digest}]
    components[ref] = c


with (audit / "dependencies.csv").open(encoding="utf-8") as f:
    for row in csv.DictReader(f):
        name = row["name"]
        license = row["declared_license"]
        if name in ("busboy", "streamsearch") and license == "REVIEW":
            source = root / "examples/integrations/node_modules" / name / "LICENSE"
            if "Permission is hereby granted" not in source.read_text():
                raise ValueError("Review example licenses")
            license = "MIT (installed LICENSE)"
        add(row["ecosystem"], name, row["version"], license, row["manifests"])

for name in (
    "opentelemetry-api",
    "opentelemetry-sdk",
    "opentelemetry-semantic-conventions",
    "typing-extensions",
):
    dist = metadata.distribution(name)
    add(
        "pypi",
        name,
        dist.version,
        dist.metadata["License-Expression"],
        "optional otel extra",
    )
    for path in dist.files or []:
        if path.name.upper().startswith(("LICENSE", "NOTICE")):
            notices.append(
                name + " " + dist.version + "\n" + path.read_text(encoding="utf8")
            )


def visit(node):
    group, name, version = node["groupId"], node["artifactId"], node["version"]
    if group != "io.github.rchefo":
        folder = args.m2 / group.replace(".", "/") / name / version
        stem = name + "-" + version
        jar = folder / (stem + ".jar")
        pom = ET.parse(folder / (stem + ".pom"))
        license = pom.findtext(".//{*}licenses/{*}license/{*}name")
        with ZipFile(jar) as z:
            if name == "commons-logging" and b"Apache License" in z.read(
                "META-INF/LICENSE.txt"
            ):
                license = "Apache-2.0"
            if not license:
                raise ValueError("Review missing Maven license " + name)
            if node["scope"] != "test":
                notices.append(
                    group
                    + ":"
                    + stem
                    + " / "
                    + license
                    + "\n"
                    + "\n".join(
                        z.read(path).decode("utf8")
                        for path in z.namelist()
                        if path.upper().startswith(
                            ("META-INF/LICENSE", "META-INF/NOTICE")
                        )
                        and not path.endswith("/")
                    )
                )
        add(
            "maven",
            name,
            version,
            license,
            "Spring tree / " + node["scope"],
            group,
            hashlib.sha256(jar.read_bytes()).hexdigest(),
        )
    for child in node.get("children", []):
        visit(child)


visit(
    json.loads(
        (root / "integrations/java/spring/target/dependencies.json").read_bytes()
    )
)
version = json.loads((root / "package.json").read_bytes())["version"]
bom = {
    "bomFormat": "CycloneDX",
    "specVersion": "1.6",
    "version": 1,
    "metadata": {
        "component": {
            "type": "application", "name": "LogVeil", "version": version,
            "licenses": [{"expression": "MIT OR Apache-2.0"}],
        },
        "properties": [
            {
                "name": "logveil:boundary",
                "value": "Resolved Cargo and npm source tree including development dependencies and optional targets, Spring dependency tree and Python otel extra. Go uses the standard library. Toolchains, host libraries and build plugins excluded.",
            }
        ],
    },
    "components": [components[key] for key in sorted(components)],
}
if args.schema:
    import jsonschema
    from referencing import Registry, Resource

    registry = Registry()
    for filename in ("spdx.schema.json", "jsf-0.82.schema.json", "bom-1.6.schema.json"):
        schema = json.loads((args.schema / filename).read_bytes())
        registry = registry.with_resource(schema["$id"], Resource.from_contents(schema))
    jsonschema.Draft7Validator(schema, registry=registry).validate(bom)
    print("CycloneDX 1.6 schema passed")
(audit / "sbom.cdx.json").write_text(
    json.dumps(bom, indent=2) + "\n", encoding="utf8", newline="\n"
)
(audit / "optional-notices.txt").write_text(
    "\n\n----\n\n".join(notices) + "\n", encoding="utf8", newline="\n"
)
print("Components", len(components))
