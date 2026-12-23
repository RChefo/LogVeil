"""Remove local Cargo source identifiers from unsigned maturin wheels."""

import base64
import csv
import hashlib
import io
import re
import zipfile
from pathlib import Path


def copy_wheel(source: Path, destination: Path) -> None:
    """Preserve the dependency graph, entry modes and verified hash algorithm."""
    with zipfile.ZipFile(source) as original:
        records = [
            name for name in original.namelist() if name.endswith(".dist-info/RECORD")
        ]
        if len(records) != 1 or any(
            name.endswith(("/RECORD.jws", "/RECORD.p7s"))
            for name in original.namelist()
        ):
            raise ValueError("Expected one unsigned wheel")
        record = records[0]
        contents = {}
        for name in original.namelist():
            if name == record:
                continue
            data = original.read(name)
            if "/sboms/" in name:
                data = re.sub(
                    rb'path\+file://[^"]*?/crates/([a-zA-Z0-9_-]+)#([0-9][a-zA-Z0-9_.+-]*)',
                    rb"pkg:cargo/\1@\2",
                    data,
                )
                if b"path+file:" in data:
                    raise ValueError("Unexpected path in wheel dependency metadata")
            contents[name] = data
        rows = io.StringIO(newline="")
        writer = csv.writer(rows)
        for name, data in contents.items():
            digest = (
                base64.urlsafe_b64encode(hashlib.sha256(data).digest())
                .decode()
                .rstrip("=")
            )
            writer.writerow([name, f"sha256={digest}", len(data)])
        writer.writerow([record, "", ""])
        contents[record] = rows.getvalue().encode()
        with zipfile.ZipFile(destination, "x") as output:
            for info in original.infolist():
                output.writestr(info, contents[info.filename])
