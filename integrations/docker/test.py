"""Test the actual local Docker image. No pull, network or writable root filesystem."""

import json
import os
import statistics
import subprocess
import sys
import time
from pathlib import Path

tag = sys.argv[1] if len(sys.argv) > 1 else "logveil:local"


def process(payload, *args, code=0):
    emulator = os.environ.get("LOGVEIL_TEST_EMULATOR")
    extra = []
    if emulator:
        path = Path(emulator).resolve(strict=True)
        extra = [
            "--platform",
            "linux/arm64",
            "--entrypoint",
            "/qemu",
            "--mount",
            f"type=bind,src={path},dst=/qemu,readonly",
        ]
        args = ("/logveil", *(args or ("redact", "--profile", "strict")))
    result = subprocess.run(
        [
            "docker",
            "run",
            "--pull=never",
            "--rm",
            "-i",
            "--network",
            "none",
            "--read-only",
            "--cap-drop",
            "ALL",
            *extra,
            tag,
            *args,
        ],
        input=payload,
        check=False,
        capture_output=True,
        timeout=90,
    )
    if result.returncode != code or b"DEMO" in result.stdout + result.stderr:
        raise RuntimeError("Unexpected container result")
    return result.stdout


assert json.loads(process(b'{"token":"DEMO","id":1}\n')) == {
    "token": "[REDACTED]",
    "id": 1,
}
assert (
    json.loads(process(b'{"mrn":"DEMO"}', "redact", "-c", "/presets/healthcare.json"))[
        "mrn"
    ]
    == "[REDACTED]"
)
assert not process(b'{"token":"DEMO"', code=3)
assert not process(b'{"token":"DEMO"}', "redact", "-c", "/missing", code=4)
assert not process(b'{"token":"DEMO"}', "redact", "--profile", "custom", code=2)
times = []
for _ in range(3):
    start = time.perf_counter()
    data = process(b'{"token":"DEMO"}\n' * 10000)
    times.append(time.perf_counter() - start)
    assert data == b'{"token":"[REDACTED]"}\n' * 10000
print(
    json.dumps(
        {
            "records": 10000,
            "elapsed": times,
            "median_records_s": round(10000 / statistics.median(times)),
        }
    )
)
