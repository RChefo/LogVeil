"""Run the shipped Python tests with only installed SDKs on the import path."""

from zipfile import ZipFile


def stage_tests(distribution, dest):
    # The source tree includes a legacy import shim. Never copy it over the wheel.
    with ZipFile(distribution / "logveil-source.zip") as source:
        for name in [
            "packages/python/test_logging.py",
            "packages/python/test_native.py",
            "tests/cases.json",
            "examples/logveil.toml",
            "examples/events.ndjson",
        ]:
            source.extract(name, dest)
    return dest / "packages/python"


def validate_discovery(result):
    if b"Ran 0 tests" in result.stderr or b"Ran " not in result.stderr:
        raise RuntimeError("Python test discovery failed")
