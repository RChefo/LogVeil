"""Stage exactly one local wheel, sanitize its Cargo metadata and check every RECORD entry."""

import json
import sys
from pathlib import Path
from zipfile import ZipFile

from check_bundle import check_wheel
from check_paths import check
from release_metadata import copy_wheel


def prepare(source: Path, destination: Path) -> Path:
    version = json.loads(Path("package.json").read_bytes())["version"].replace(
        "-rc.", "rc"
    )
    (wheel,) = source.glob(f"logveil_sdk-{version}-*.whl")
    destination.mkdir(parents=True, exist_ok=True)
    path = destination / wheel.name
    copy_wheel(wheel, path)
    with ZipFile(path) as archive:
        check_wheel(archive)
    check(path.name, path.read_bytes())
    return path


if __name__ == "__main__":
    print(prepare(Path(sys.argv[1]), Path(sys.argv[2])))
