"""Check how audit validation treats direct evidence and research uncertainty."""

import json
from pathlib import Path
import subprocess
import sys
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed/scripts/validate-audit.py"
EXAMPLE = ROOT / "examples/audit"


class ResearchEvidenceTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((EXAMPLE / "plan.json").read_text(encoding="utf-8"))
        self.report = json.loads((EXAMPLE / "report.json").read_text(encoding="utf-8"))

    def validate(self, expected_status):
        run = subprocess.run(
            [sys.executable, str(RUNNER), "-"],
            input=json.dumps({"plan": self.plan, "report": self.report}),
            capture_output=True,
            text=True,
            check=False,
            timeout=10,
        )
        self.assertEqual(run.returncode, {"COMPLETE": 0, "PARTIAL": 1, "INVALID": 2}[expected_status], run.stderr)
        result = json.loads(run.stdout)
        self.assertEqual(result["status"], expected_status)
        return result

    def result(self, check_id):
        return next(row for row in self.report["results"] if row["id"] == check_id)

    def test_observed_reproduced_and_legacy_reports(self):
        verified = self.validate("COMPLETE")
        for row in self.report["results"]:
            row.pop("evidenceKind", None)
        legacy = self.validate("COMPLETE")
        self.assertEqual(legacy["coverage"], verified["coverage"])

    def test_research_kinds_cannot_verify_results(self):
        for claim in ("checked", "issue", "na"):
            for kind in ("hypothesis", "research-needed"):
                with self.subTest(status=claim, evidenceKind=kind):
                    row = self.result("ux-recover-atlas")
                    reason = "Observe first-time users trying to recover from the empty result."
                    row.update(status=claim, evidenceKind=kind, reason=reason)
                    result = self.validate("PARTIAL")
                    ux_coverage = result["coverage"]["groups"]["ux"]
                    self.assertEqual(ux_coverage["unverified"], 1)
                    self.assertEqual(ux_coverage["covered"], 0)
                    self.assertTrue(any(reason in problem for problem in result["problems"]))

    def test_reason_required_when_research_is_needed(self):
        row = self.result("ux-recover-atlas")
        row.update(status="unverified", evidenceKind="research-needed")
        result = self.validate("PARTIAL")
        self.assertTrue(any("specific reason" in problem for problem in result["problems"]))

    def test_unrecognized_kind_is_invalid(self):
        for value in ("predicted-gaze", "", None, 4):
            with self.subTest(evidenceKind=value):
                row = self.result("ui-empty-contrast")
                row["evidenceKind"] = value
                result = self.validate("INVALID")
                self.assertTrue(any("evidenceKind" in problem for problem in result["problems"]))

    def test_research_kind_cannot_verify_fix(self):
        self.report["fixes"] = [{
            "finding": "2",
            "evidenceKind": "hypothesis",
            "evidence": "The proposed shortcut should help first-time users find results.",
            "reason": "Run the original recovery task against the proposed shortcut.",
        }]
        result = self.validate("PARTIAL")
        self.assertEqual(result["coverage"]["fixes"]["unverified"], 1)
        self.assertEqual(result["coverage"]["fixes"]["covered"], 0)


if __name__ == "__main__":
    unittest.main()
