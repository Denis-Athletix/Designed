"""Verify the package tools agree on which Finder metadata to ignore."""

import importlib.util
import json
import os
from pathlib import Path
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]


def load_script(name, filename):
    spec = importlib.util.spec_from_file_location(name, ROOT / "scripts" / filename)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


validate = load_script("validate", "validate.py")
smoke_install = load_script("smoke_install", "smoke-install.py")


class PackageManifestTests(unittest.TestCase):
    def setUp(self):
        temporary = TemporaryDirectory(prefix="designed-package-test-")
        self.addCleanup(temporary.cleanup)
        self.payload = Path(temporary.name) / "designed"
        (self.payload / "scripts").mkdir(parents=True)
        (self.payload / "SKILL.md").write_text("# Designed\n", encoding="utf-8")
        (self.payload / "scripts" / "update.py").touch()
        validator_paths = patch.multiple(
            validate, SKILL=self.payload, MANIFEST=self.payload / "manifest.json",
        )
        validator_paths.start()
        self.addCleanup(validator_paths.stop)

    def test_only_exact_regular_finder_metadata_is_excluded(self):
        expected_manifest = validate.manifest_contents()
        expected_payload = smoke_install.payload(self.payload)
        for directory in (self.payload, self.payload / "scripts"):
            (directory / ".DS_Store").write_bytes(b"local Finder metadata")

        self.assertEqual(validate.manifest_contents(), expected_manifest)
        self.assertEqual(smoke_install.payload(self.payload), expected_payload)

        extra = Path("scripts/.DS_Store.backup")
        (self.payload / extra).write_bytes(b"user file")
        self.assertIn(extra.as_posix(), json.loads(validate.manifest_contents()))
        self.assertIn(extra, smoke_install.payload(self.payload))

    def test_finder_metadata_name_does_not_hide_symlink(self):
        (self.payload / ".DS_Store").symlink_to("SKILL.md")
        with self.assertRaisesRegex(ValueError, "Symlink"):
            validate.manifest_contents()
        with self.assertRaisesRegex(ValueError, "Symlink"):
            smoke_install.payload(self.payload)

    @unittest.skipUnless(hasattr(os, "mkfifo"), "Requires named pipes")
    def test_finder_metadata_name_does_not_hide_fifo(self):
        os.mkfifo(self.payload / ".DS_Store")
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            validate.manifest_contents()
        with self.assertRaisesRegex(ValueError, "Unsupported"):
            smoke_install.payload(self.payload)


if __name__ == "__main__":
    unittest.main()
