"""Regression tests for the local release checks. Only synthetic paths are used."""

import io
import json
import tempfile
import unittest
import zipfile
from pathlib import Path

import check_paths
from check_bundle import check_wheel, digest
from release_metadata import copy_wheel
from verify_preview import verify


class DistributionTests(unittest.TestCase):
    def test_approved_inputs_are_bound_to_one_revision(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            evidence = {
                "source": "abc",
                "run_id": "123",
                "signed": False,
                "version": json.loads(Path("package.json").read_bytes())["version"],
            }
            actual = json.dumps(evidence).encode()
            record = path / "revision.json"
            record.write_bytes(actual)
            listing = f"{digest(actual)}  revision.json\n".encode()
            (path / "SHA256SUMS.txt").write_bytes(listing)
            expected = digest(listing)
            verify(path, "abc", "123", expected)
            for revision, run, approved in (
                ("bad", "123", expected),
                ("abc", "124", expected),
                ("abc", "123", "0" * 64),
            ):
                with self.assertRaises(ValueError):
                    verify(path, revision, run, approved)
            record.write_bytes(b"changed")
            with self.assertRaisesRegex(ValueError, "asset digest"):
                verify(path, "abc", "123", expected)
            record.write_bytes(actual)
            (path / "extra").write_bytes(b"unexpected")
            with self.assertRaisesRegex(ValueError, "asset set"):
                verify(path, "abc", "123", expected)

    def test_archive_in_archive(self):
        inner = io.BytesIO()
        with zipfile.ZipFile(inner, "w") as nested:
            nested.writestr("native.dll", ("C:" + "/Users/test/app").encode("utf-16le"))
        with self.assertRaisesRegex(ValueError, "Machine-specific"):
            check_paths.check("test.whl", inner.getvalue())
        for name in [".npmrc", "source/.env", "../item", "project/.local/x"]:
            with self.assertRaises(ValueError):
                check_paths.check(name, b"synthetic")

    def test_hosted_build_paths(self):
        for root in ("/Users/runner", "/home/runner", "D:" + "/a/LogVeil"):
            path = root + "/work/LogVeil/target/release/liblogveil_node.dylib"
            for encoding in ("utf-8", "utf-16le"):
                with self.assertRaisesRegex(ValueError, "Machine-specific"):
                    check_paths.check("logveil.node", path.encode(encoding))
        check_paths.check("logveil.node", b"@rpath/logveil.node")

    def test_wheel_refs_and_record(self):
        with tempfile.TemporaryDirectory() as folder:
            original = Path(folder, "local.whl")
            packaged = Path(folder, "shipped.whl")
            metadata = "example.dist-info/sboms/engine.cdx.json"
            reference = (
                "path+file:" + "///synthetic/checkout/crates/logveil-core#0.1.0-rc.4"
            )
            with zipfile.ZipFile(original, "w") as z:
                z.writestr(
                    metadata,
                    json.dumps({"bom-ref": reference, "dependsOn": [reference]}),
                )
                z.writestr("logveil_sdk/py.typed", "")
                z.writestr("logveil_sdk/THIRD-PARTY.txt", "test")
                z.writestr("example.dist-info/RECORD", "")
                z.writestr("logveil_sdk/native.so", b"synthetic")
            copy_wheel(original, packaged)
            with zipfile.ZipFile(packaged) as z:
                check_wheel(z)
                bom = json.loads(z.read(metadata))
                self.assertEqual(bom["bom-ref"], "pkg:cargo/logveil-core@0.1.0-rc.4")
                self.assertEqual(bom["dependsOn"], [bom["bom-ref"]])
                self.assertEqual(z.read("logveil_sdk/native.so"), b"synthetic")
            check_paths.check(packaged.name, packaged.read_bytes())


if __name__ == "__main__":
    unittest.main()
