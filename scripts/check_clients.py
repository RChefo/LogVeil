"""Run native client suites against the just-built CLI."""

import json
import os
import shutil
import subprocess
from pathlib import Path

root = Path(__file__).resolve().parents[1]
version = json.loads((root / "package.json").read_bytes())["version"]
binary = root / "target/release" / ("logveil.exe" if os.name == "nt" else "logveil")
env = dict(os.environ, LOGVEIL_BIN=str(binary.resolve(strict=True)))
# Hosted Linux egress can be rate limited by Central. Scope the mirror to
# this invocation and require strict checksums, without changing user settings.
maven = ["mvn", "-B", "-ntp"]
if os.getenv("LOGVEIL_CI_MAVEN_MIRROR") == "1":
    maven.extend(["-C", "-s", str(root / "scripts/ci-maven.xml")])
for path, cmd in [
    ("go", ["go", "vet", "./..."]),
    ("go", ["go", "test", "-count=1", "-cover", "./..."]),
    ("go", ["go", "run", "./cmd/example"]),
    ("java", [*maven, "verify"]),
    (
        "java",
        ["java", "-cp", f"client/target/logveil-client-{version}.jar", "Example.java"],
    ),
]:
    tool = shutil.which(cmd[0])
    if not tool:
        raise RuntimeError("Missing " + cmd[0])
    subprocess.run(
        [tool, *cmd[1:]],
        cwd=root / "integrations" / path,
        env=env,
        check=True,
        timeout=600,
    )
