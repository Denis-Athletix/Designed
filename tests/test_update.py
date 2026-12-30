"""Exercise Designed's updater with a local Git repository."""

from contextlib import redirect_stdout
from hashlib import sha256
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
UPDATER = ROOT / "designed" / "scripts" / "update.py"
OFFICIAL_ORIGIN = "git@github.com:Denis-Athletix/Designed.git"


def manifest(payload):
    files = {
        path.relative_to(payload).as_posix(): sha256(path.read_bytes()).hexdigest()
        for path in payload.rglob("*")
        if path.is_file() and path.name != "manifest.json"
    }
    (payload / "manifest.json").write_text(json.dumps(files), encoding="utf-8")


def load_updater(path):
    spec = importlib.util.spec_from_file_location("designed_update", path)
    updater = importlib.util.module_from_spec(spec)
    with patch.object(sys, "dont_write_bytecode", True):
        spec.loader.exec_module(updater)
    return updater


class UpdaterTests(unittest.TestCase):
    def setUp(self):
        if not shutil.which("git"):
            self.skipTest("Requires Git")
        temporary = TemporaryDirectory(prefix="designed-update-test-")
        self.addCleanup(temporary.cleanup)
        self.directory = Path(temporary.name).resolve()
        self.upstream = self.directory / "upstream"
        self.upstream.mkdir()
        environment = patch.dict(os.environ, {
            "GIT_CONFIG_GLOBAL": os.devnull,
            "GIT_CONFIG_NOSYSTEM": "1",
            "GIT_NO_REPLACE_OBJECTS": "1",
            "XDG_CACHE_HOME": str(self.directory / "cache"),
        })
        environment.start()
        self.addCleanup(environment.stop)
        self.updater = load_updater(UPDATER)
        remote = patch.object(self.updater, "UPSTREAM", self.upstream.as_uri())
        remote.start()
        self.addCleanup(remote.stop)

        self.git(self.upstream, "init", "--initial-branch=main")
        payload = self.upstream / "designed"
        (payload / "scripts").mkdir(parents=True)
        shutil.copyfile(UPDATER, payload / "scripts" / "update.py")
        self.commit("Original rules")
        self.initial = self.git(self.upstream, "rev-parse", "HEAD")
        self.project = self.directory / "project"
        self.installed = self.project / ".agents" / "skills" / "designed"
        shutil.copytree(payload, self.installed)
        self.alias = self.project / ".claude" / "skills" / "designed"
        self.alias.parent.mkdir(parents=True)
        self.alias.symlink_to(self.installed, target_is_directory=True)

    def git(self, directory, *arguments):
        result = subprocess.run(
            ["git", "-C", str(directory), "-c", "user.name=Fixture",
             "-c", "user.email=fixture@example.invalid", *arguments],
            capture_output=True, text=True, timeout=20,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        return result.stdout.strip()

    def commit(self, title):
        payload = self.upstream / "designed"
        (payload / "SKILL.md").write_text(f"# {title}\n", encoding="utf-8")
        manifest(payload)
        self.git(self.upstream, "add", "designed")
        self.git(self.upstream, "commit", "-m", title)
        return self.git(self.upstream, "rev-parse", "HEAD")

    def checkout(self):
        checkout = self.directory / "checkout"
        self.git(self.directory, "clone", str(self.upstream), str(checkout))
        self.git(checkout, "remote", "set-url", "origin", OFFICIAL_ORIGIN)
        return checkout

    def assert_status(self, result, expected):
        self.assertEqual(result["status"], expected, result)
        self.assertIsInstance(result.get("reason"), str)
        self.assertTrue(result["reason"])
        self.assertNotIn(str(self.directory), json.dumps(result))

    def assert_rules(self, payload, title):
        self.assertEqual((payload / "SKILL.md").read_text(encoding="utf-8"), f"# {title}\n")

    def test_current_install(self):
        self.assert_status(self.updater.update(self.installed), "current")
        self.assert_rules(self.installed, "Original rules")

    def test_update_shared_install_via_claude_alias(self):
        self.commit("Updated rules")
        with patch.object(self.updater, "__file__", str(self.alias / "scripts" / "update.py")):
            output = io.StringIO()
            with redirect_stdout(output):
                try:
                    code = self.updater.main()
                except SystemExit as error:
                    code = error.code
            self.assertIn(code, {None, 0})
            self.assert_status(json.loads(output.getvalue()), "updated")
        self.assertTrue(self.alias.is_symlink())
        self.assertEqual(self.alias.resolve(), self.installed)
        self.assert_rules(self.alias, "Updated rules")
        self.assert_status(self.updater.update(self.installed), "current")

    def test_offline_keeps_installed_copy(self):
        with patch.object(self.updater, "UPSTREAM", (self.directory / "absent").as_uri()):
            self.assert_status(self.updater.update(self.installed), "offline")
        self.assert_rules(self.installed, "Original rules")

    def test_edited_payload_is_kept(self):
        self.commit("Updated rules")
        (self.installed / "SKILL.md").write_text("# Local rules\n", encoding="utf-8")
        self.assert_status(self.updater.update(self.installed), "skipped")
        self.assert_rules(self.installed, "Local rules")

    def test_unlisted_file_or_symlink_keeps_payload(self):
        self.commit("Updated rules")
        extra = self.installed / "extra.txt"
        extra.write_text("keep me", encoding="utf-8")
        self.assert_status(self.updater.update(self.installed), "skipped")
        self.assertEqual(extra.read_text(encoding="utf-8"), "keep me")
        extra.unlink()

        target = self.directory / "private.txt"
        target.write_text("# Original rules\n", encoding="utf-8")
        skill = self.installed / "SKILL.md"
        skill.unlink()
        skill.symlink_to(target)
        self.assert_status(self.updater.update(self.installed), "skipped")
        self.assertTrue(skill.is_symlink())
        self.assertEqual(target.read_text(encoding="utf-8"), "# Original rules\n")

    def test_finder_metadata_does_not_block_update(self):
        self.commit("Updated rules")
        for directory in (self.installed, self.installed / "scripts"):
            (directory / ".DS_Store").write_bytes(b"local Finder metadata")

        self.assert_status(self.updater.update(self.installed), "updated")
        self.assert_rules(self.installed, "Updated rules")

    def test_finder_metadata_name_does_not_hide_other_entries(self):
        self.commit("Updated rules")
        entry = self.installed / ".DS_Store"
        entry.symlink_to(self.installed / "SKILL.md")
        self.assert_status(self.updater.update(self.installed), "skipped")
        self.assertTrue(entry.is_symlink())
        entry.unlink()

        entry.mkdir()
        nested = entry / "local.txt"
        nested.write_text("keep me", encoding="utf-8")
        self.assert_status(self.updater.update(self.installed), "skipped")
        self.assertEqual(nested.read_text(encoding="utf-8"), "keep me")

    @unittest.skipUnless(hasattr(os, "mkfifo"), "Requires named pipes")
    def test_finder_metadata_name_does_not_hide_fifo(self):
        self.commit("Updated rules")
        fifo = self.installed / ".DS_Store"
        os.mkfifo(fifo)
        self.assert_status(self.updater.update(self.installed), "skipped")
        self.assertTrue(fifo.exists())

    def test_release_upgrade_from_d24(self):
        baseline = os.environ.get("DESIGNED_TEST_D24_REF")
        if not baseline:
            self.skipTest("Set DESIGNED_TEST_D24_REF to the D24 release commit")
        baseline = self.git(ROOT, "rev-parse", "--verify", f"{baseline}^{{commit}}")
        self.upstream = self.directory / "release-upstream"
        self.git(self.directory, "clone", "--no-checkout", str(ROOT), str(self.upstream))
        self.git(self.upstream, "checkout", "-B", "main", baseline)
        checkout = self.checkout()
        checkout_payload = checkout / "designed"
        checkout_updater = load_updater(checkout_payload / "scripts" / "update.py")

        shutil.rmtree(self.installed)
        shutil.copytree(checkout_payload, self.installed)
        previous_updater = load_updater(self.installed / "scripts" / "update.py")
        previous_manifest = (self.installed / "manifest.json").read_bytes()
        previous_rules = (self.installed / "SKILL.md").read_bytes()

        # Build the current manifest in a temporary release copy.
        release = self.directory / "release"
        release.mkdir()
        for path in (*ROOT.glob("*.md"), ROOT / "LICENSE", ROOT / "package.json",
                     ROOT / "package-lock.json"):
            shutil.copyfile(path, release / path.name)
        for name in ("designed", "docs", "examples", "scripts"):
            if (ROOT / name).is_dir():
                shutil.copytree(ROOT / name, release / name, symlinks=True)
        for directory in (release / "designed", release / "designed" / "scripts"):
            (directory / ".DS_Store").write_bytes(b"local Finder metadata")
        validation = subprocess.run(
            [sys.executable, str(release / "scripts" / "validate.py"), "--write-manifest"],
            capture_output=True, text=True, timeout=20, check=False,
        )
        self.assertEqual(validation.returncode, 0, validation.stderr)
        candidate = release / "designed"
        current_manifest = (candidate / "manifest.json").read_bytes()
        self.assertNotEqual(current_manifest, previous_manifest)
        self.assertNotIn(b".DS_Store", current_manifest)

        published = self.upstream / "designed"
        shutil.rmtree(published)
        shutil.copytree(candidate, published, ignore=shutil.ignore_patterns(".DS_Store", "__pycache__"))
        self.git(self.upstream, "add", "designed")
        self.git(self.upstream, "commit", "-m", "Publish candidate package")
        candidate_head = self.git(self.upstream, "rev-parse", "HEAD")

        rules = self.installed / "SKILL.md"
        edited_rules = previous_rules + b"\nLocal edits\n"
        with patch.object(previous_updater, "UPSTREAM", self.upstream.as_uri()):
            rules.write_bytes(edited_rules)
            self.assert_status(previous_updater.update(self.alias), "skipped")
            self.assertEqual(rules.read_bytes(), edited_rules)
            self.assertEqual((self.installed / "manifest.json").read_bytes(), previous_manifest)

            rules.write_bytes(previous_rules)
            metadata = self.installed / ".DS_Store"
            metadata.write_bytes(b"local Finder metadata")
            self.assert_status(previous_updater.update(self.alias), "skipped")
            self.assertEqual(metadata.read_bytes(), b"local Finder metadata")
            metadata.unlink()

            self.assert_status(previous_updater.update(self.alias), "updated")
            self.assertTrue(self.alias.is_symlink())
            self.assertEqual((self.alias / "manifest.json").read_bytes(), current_manifest)
            self.assertEqual(rules.read_bytes(), (published / "SKILL.md").read_bytes())
            self.assertEqual(
                (self.alias / "scripts" / "update.py").read_bytes(), UPDATER.read_bytes(),
            )
        checkout_rules = checkout_payload / "SKILL.md"
        with patch.object(checkout_updater, "UPSTREAM", self.upstream.as_uri()):
            checkout_rules.write_bytes(edited_rules)
            self.assert_status(checkout_updater.update(checkout_payload), "skipped")
            self.assertEqual(checkout_rules.read_bytes(), edited_rules)
            self.assertEqual(self.git(checkout, "rev-parse", "HEAD"), baseline)

            self.git(checkout, "restore", "designed/SKILL.md")
            self.assert_status(checkout_updater.update(checkout_payload), "updated")
            self.assertEqual(self.git(checkout, "rev-parse", "HEAD"), candidate_head)
            self.assertEqual((checkout_payload / "manifest.json").read_bytes(), current_manifest)
            self.assertEqual(self.git(checkout, "status", "--porcelain"), "")

        for payload in (self.alias, checkout_payload):
            current_updater = load_updater(payload / "scripts" / "update.py")
            with patch.object(current_updater, "UPSTREAM", self.upstream.as_uri()):
                self.assert_status(current_updater.update(payload), "current")

    def test_invalid_local_manifest_keeps_payload(self):
        self.commit("Updated rules")
        local_manifest = self.installed / "manifest.json"
        original = json.loads(local_manifest.read_text(encoding="utf-8"))
        for contents in (
            "invalid json",
            json.dumps({**original, "../outside": "0" * 64}),
        ):
            with self.subTest(contents=contents):
                local_manifest.write_text(contents, encoding="utf-8")
                self.assert_status(self.updater.update(self.installed), "skipped")
                self.assert_rules(self.installed, "Original rules")

    def test_invalid_upstream_payload_keeps_copy(self):
        self.commit("Updated rules")
        (self.upstream / "designed" / "SKILL.md").write_text("# Unlisted edit\n", encoding="utf-8")
        self.git(self.upstream, "commit", "-am", "Break manifest")
        self.assert_status(self.updater.update(self.installed), "skipped")
        self.assert_rules(self.installed, "Original rules")

    def test_failed_install_restores_previous_copy(self):
        self.commit("Updated rules")
        replace = os.replace
        install_attempts = []

        def replace_with_one_failure(source, destination, *args, **kwargs):
            if Path(destination) == self.installed and not install_attempts:
                install_attempts.append(source)
                raise OSError("Simulated install failure")
            return replace(source, destination, *args, **kwargs)

        with patch.object(self.updater.os, "replace", side_effect=replace_with_one_failure):
            self.assert_status(self.updater.update(self.installed), "skipped")
        self.assertEqual(len(install_attempts), 1)
        self.assert_rules(self.installed, "Original rules")
        self.assert_status(self.updater.update(self.installed), "updated")
        self.assert_rules(self.installed, "Updated rules")

    def test_clean_checkout_fast_forwards_main(self):
        checkout = self.checkout()
        new_head = self.commit("Updated rules")
        self.assert_status(self.updater.update(checkout / "designed"), "updated")
        self.assertEqual(self.git(checkout, "rev-parse", "HEAD"), new_head)
        self.assert_rules(checkout / "designed", "Updated rules")
        self.assert_status(self.updater.update(checkout / "designed"), "current")

    def test_invalid_upstream_payload_does_not_fast_forward_checkout(self):
        checkout = self.checkout()
        self.commit("Updated rules")
        (self.upstream / "designed" / "manifest.json").write_text("{}", encoding="utf-8")
        self.git(self.upstream, "commit", "-am", "Break manifest")
        self.assert_status(self.updater.update(checkout / "designed"), "skipped")
        self.assertEqual(self.git(checkout, "rev-parse", "HEAD"), self.initial)
        self.assert_rules(checkout / "designed", "Original rules")
        self.assertEqual(self.git(checkout, "status", "--porcelain"), "")

    def test_checkout_with_edits_or_other_branch_is_preserved(self):
        checkout = self.checkout()
        self.commit("Updated rules")
        payload = checkout / "designed"
        (payload / "SKILL.md").write_text("# Local rules\n", encoding="utf-8")
        self.assert_status(self.updater.update(payload), "skipped")
        self.assert_rules(payload, "Local rules")

        self.git(checkout, "restore", "designed/SKILL.md")
        self.git(checkout, "switch", "--create", "local-feature")
        self.assert_status(self.updater.update(payload), "skipped")
        self.assertEqual(self.git(checkout, "branch", "--show-current"), "local-feature")
        self.assertEqual(self.git(checkout, "rev-parse", "HEAD"), self.initial)

    def test_diverged_main_is_preserved(self):
        checkout = self.checkout()
        self.commit("Updated rules")
        local = checkout / "LOCAL.md"
        local.write_text("Independent commit", encoding="utf-8")
        self.git(checkout, "add", "LOCAL.md")
        self.git(checkout, "commit", "-m", "Local commit")
        local_head = self.git(checkout, "rev-parse", "HEAD")
        self.assert_status(self.updater.update(checkout / "designed"), "skipped")
        self.assertEqual(self.git(checkout, "rev-parse", "HEAD"), local_head)
        self.assertEqual(local.read_text(encoding="utf-8"), "Independent commit")

    def test_enclosing_project_checkout_is_untouched(self):
        self.git(self.project, "init", "--initial-branch=main")
        self.git(self.project, "remote", "add", "origin", "https://example.invalid/project.git")
        (self.project / ".gitignore").write_text(
            "/.agents/skills/designed/\n/.claude/skills/designed\n", encoding="utf-8",
        )
        self.git(self.project, "add", ".gitignore")
        self.git(self.project, "commit", "-m", "Project baseline")
        self.assertEqual(self.git(self.project, "status", "--porcelain"), "")
        head = self.git(self.project, "rev-parse", "HEAD")
        self.commit("Updated rules")
        self.assert_status(self.updater.update(self.installed), "updated")
        self.assert_rules(self.installed, "Updated rules")
        self.assertEqual(self.git(self.project, "rev-parse", "HEAD"), head)
        self.assertEqual(
            self.git(self.project, "remote", "get-url", "origin"),
            "https://example.invalid/project.git",
        )
        self.assertEqual(self.git(self.project, "status", "--porcelain"), "")


if __name__ == "__main__":
    unittest.main()
