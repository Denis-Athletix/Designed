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
        spec = importlib.util.spec_from_file_location("designed_update", UPDATER)
        self.updater = importlib.util.module_from_spec(spec)
        spec.loader.exec_module(self.updater)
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
