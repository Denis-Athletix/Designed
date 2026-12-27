from argparse import Namespace
import importlib.util
import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from unittest.mock import patch


HELPER = Path(__file__).resolve().parents[1] / "designed" / "scripts" / "visual-rollback.py"
SPEC = importlib.util.spec_from_file_location("visual_rollback", HELPER)
ROLLBACK = importlib.util.module_from_spec(SPEC)
SPEC.loader.exec_module(ROLLBACK)


class VisualRollbackTest(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.root = Path(directory.name).resolve()
        self.live = self.root / "live"
        self.candidate = self.root / "candidate"
        for source in (self.live, self.candidate):
            source.mkdir()
            (source / "unrelated.js").write_text("work in progress\n")
            (source / "view.css").write_text("user-edit\nfirst-render\n")
        (self.live / "view.css").write_text("user-edit\nregressed\n")
        self.receipt = self.root / "receipt.json"
        self.plan = self.root / "plan.json"
        self.verification = self.root / "verification.json"
        self.checks = [
            {"id": kind, "kind": kind, "condition": {"screen": "/results", "state": "populated",
             "viewport": "390x844", "theme": "light", "data": "long fixture"}}
            for kind in ("regression", "preserved", "anti-slop")
        ]
        self.plan.write_text(json.dumps({"checks": self.checks}))
        for side in ("baseline", "live", "candidate"):
            (self.root / f"{side}.txt").write_text(f"{side} runtime evidence")

    def cli(self, *args):
        result = subprocess.run([sys.executable, str(HELPER), *map(str, args)],
                                capture_output=True, text=True, timeout=10)
        return result.returncode, json.loads(result.stdout or result.stderr)

    def stage(self, *paths):
        return self.cli("stage", "--live", self.live, "--candidate", self.candidate,
                        "--receipt", self.receipt, "--plan", self.plan,
                        "--paths", *(paths or ("view.css",)))

    def promote(self):
        return self.cli("promote", "--receipt", self.receipt, "--verification", self.verification)

    def evidence(self, receipt):
        def result(side, outcome):
            return {"status": outcome, "evidence": [str(self.root / f"{side}.txt")]}
        checks = []
        for check in self.checks:
            regression = check["kind"] == "regression"
            entry = {**check, "live": result("live", "failed" if regression else "passed"),
                     "candidate": result("candidate", "passed")}
            if regression:
                entry["baseline"] = result("baseline", "passed")
            checks.append(entry)
        return {
            "live_hash": receipt["live_hash"], "candidate_hash": receipt["candidate_hash"],
            "independent": True, "scope_review": "passed", "checks": checks,
        }

    def staged_results(self, *paths):
        result, receipt = self.stage(*paths)
        self.assertEqual(result, 0, receipt)
        verification = self.evidence(receipt)
        self.verification.write_text(json.dumps(verification))
        return verification

    def assert_live_regressed(self):
        self.assertEqual((self.live / "view.css").read_text(), "user-edit\nregressed\n")

    def test_promotes_exact_scoped_content_preserving_user_edits(self):
        self.staged_results()
        self.assert_live_regressed()
        result, promotion = self.promote()
        self.assertEqual(result, 0, promotion)
        self.assertEqual(promotion["status"], "promoted")
        self.assertEqual(promotion["paths"], ["view.css"])
        self.assertEqual(len(promotion["evidence_hashes"]), 3)
        self.assertEqual((self.live / "view.css").read_text(), "user-edit\nfirst-render\n")
        self.assertEqual((self.live / "unrelated.js").read_text(), "work in progress\n")
        self.assertEqual(self.promote()[0], 1)

    def test_stage_rejects_unscoped_delta_or_new_file(self):
        (self.candidate / "unrelated.js").write_text("lost unrelated change\n")
        self.assertIn("declared paths", self.stage()[1]["error"])
        self.assertFalse(self.receipt.exists())
        (self.candidate / "unrelated.js").write_text("work in progress\n")
        (self.candidate / "new.css").write_text("new")
        self.assertIn("Both trees must contain", self.stage("view.css", "new.css")[1]["error"])
        self.assert_live_regressed()

    def test_stage_rejects_path_traversal_and_symlinks(self):
        self.assertIn("Invalid scoped path", self.stage("../view.css")[1]["error"])
        (self.candidate / "view.css").unlink()
        (self.candidate / "view.css").symlink_to(self.live / "view.css")
        self.assertEqual(self.stage()[0], 1)
        self.assertFalse(self.receipt.exists())
        self.assert_live_regressed()

    def test_rejects_drift_in_either_tree(self):
        self.staged_results()
        for source in (self.live, self.candidate):
            with self.subTest(source=source):
                (source / "unrelated.js").write_text("new edit\n")
                self.assertEqual(self.promote()[0], 1)
                self.assertEqual((source / "unrelated.js").read_text(), "new edit\n")
                self.assert_live_regressed()
                (source / "unrelated.js").write_text("work in progress\n")

    def test_rejects_unverified_and_mismatched_results(self):
        self.staged_results()
        receipt = json.loads(self.receipt.read_text())
        cases = (
            ("hash", lambda data: data.update(live_hash="wrong"), "exact staged snapshots"),
            ("independence", lambda data: data.update(independent=False), "Independent final review"),
            ("scope", lambda data: data.update(scope_review="unverified"), "scoped source diff"),
            ("missing check", lambda data: data["checks"].pop(), "Plan regression"),
            ("mismatched viewport", lambda data: data["checks"][0].update(
                condition={**self.checks[0]["condition"], "viewport": "400x600"}), "conditions differ"),
            ("baseline", lambda data: data["checks"][0]["baseline"].update(
                status="unverified"), "Missing earlier passing state"),
            ("missing evidence", lambda data: data["checks"][0]["candidate"].update(
                evidence=[str(self.root / "absent")]), "No such file"),
            ("reused capture", lambda data: data["checks"][0]["candidate"].update(
                evidence=[str(self.root / "live.txt")]), "separate baseline, live and candidate captures"),
            ("failed preserved outcome", lambda data: data["checks"][1]["candidate"].update(
                status="failed"), "passing candidate result"),
            ("failed Anti-Slop", lambda data: data["checks"][2]["candidate"].update(
                status="failed"), "passing candidate result"),
        )
        for name, edit, failure in cases:
            with self.subTest(name=name):
                verification = self.evidence(receipt)
                edit(verification)
                self.verification.write_text(json.dumps(verification))
                code, result = self.promote()
                self.assertEqual(code, 1)
                self.assertIn(failure, result["error"])
                self.assert_live_regressed()

    def test_write_failure_restores_already_replaced_files(self):
        (self.live / "z.css").write_text("live content")
        (self.candidate / "z.css").write_text("candidate content")
        self.staged_results("view.css", "z.css")
        original_replace = ROLLBACK.os.replace

        def fail_on_second(source, target):
            if target.name == "z.css":
                raise OSError("injected write failure")
            original_replace(source, target)

        args = Namespace(receipt=self.receipt, verification=self.verification)
        with patch.object(ROLLBACK.os, "replace", side_effect=fail_on_second):
            with self.assertRaisesRegex(OSError, "injected write failure"):
                ROLLBACK.promote(args)
        self.assert_live_regressed()
        self.assertEqual((self.live / "z.css").read_text(), "live content")
        self.assertEqual(list(self.live.glob(".designed-rollback-*")), [])

    def test_recovery_keeps_a_concurrent_user_edit_and_retains_a_backup(self):
        (self.live / "z.css").write_text("live content")
        (self.candidate / "z.css").write_text("candidate content")
        self.staged_results("view.css", "z.css")
        original_replace = ROLLBACK.os.replace

        def concurrent_edit(source, target):
            if target.name == "z.css":
                (self.live / "view.css").write_text("concurrent user edit\n")
                raise OSError("injected write failure")
            original_replace(source, target)

        args = Namespace(receipt=self.receipt, verification=self.verification)
        with patch.object(ROLLBACK.os, "replace", side_effect=concurrent_edit):
            with self.assertRaisesRegex(ValueError, "Concurrent edit preserved"):
                ROLLBACK.promote(args)
        self.assertEqual((self.live / "view.css").read_text(), "concurrent user edit\n")
        self.assertEqual((self.live / "z.css").read_text(), "live content")
        backups = list(self.live.glob(".designed-rollback-*"))
        self.assertEqual(len(backups), 1)
        self.assertEqual(backups[0].read_text(), "user-edit\nregressed\n")


if __name__ == "__main__":
    unittest.main()
