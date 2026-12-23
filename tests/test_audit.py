"""Exercise the shipped audit validator as a command-line tool."""

from copy import deepcopy
import json
from pathlib import Path
import re
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed" / "scripts" / "validate-audit.py"
REFERENCE_DIR = ROOT / "designed" / "references"
EXAMPLE = ROOT / "examples" / "audit"
EXIT_CODES = {"COMPLETE": 0, "PARTIAL": 1, "INVALID": 2}

EXPANDED_CHECKS = {
    "accessibility": (
        "SCREEN-12",
        "Shift+Tab from the results returns to Filters, where the visible focus outline clears the outline of the panel.",
    ),
    "motion": ("SCREEN-08", None),
    "stress": (
        "SCREEN-02",
        "At 320 × 720 CSS pixels, the Filters summary and query input share a row without clipping the label.",
    ),
    "consistency": (
        "SCREEN-13",
        "All statuses and Archived use the same typography and padding. The pressed option alone uses the selected fill.",
    ),
    "measurements": (
        None,
        "Chromium layout geometry at 1280 × 720 CSS pixels shows no horizontal scroll in main.",
    ),
}


class AuditValidatorTests(unittest.TestCase):
    def setUp(self):
        self.plan = json.loads((EXAMPLE / "plan.json").read_text(encoding="utf-8"))
        self.report = json.loads((EXAMPLE / "report.json").read_text(encoding="utf-8"))

    def run_cli(self, args, *, data=None, status):
        result = subprocess.run(
            [sys.executable, RUNNER, *args],
            cwd=ROOT,
            capture_output=True,
            input=data,
            text=True,
            timeout=10,
        )
        self.assertEqual(result.returncode, EXIT_CODES[status], result.stdout + result.stderr)
        output = json.loads(result.stdout)
        self.assertEqual(output["status"], status)
        self.assertIn("coverage", output)
        self.assertIn("problems", output)
        return output

    def validate(self, status, *, stdin=False):
        with TemporaryDirectory() as directory:
            plan = Path(directory) / "plan.json"
            report = Path(directory) / "report.json"
            plan.write_text(json.dumps(self.plan), encoding="utf-8")
            contents = json.dumps(self.report)
            if stdin:
                return self.run_cli([plan, "-"], data=contents, status=status)
            report.write_text(contents, encoding="utf-8")
            return self.run_cli([plan, report], status=status)

    def result(self, check_id):
        return next(row for row in self.report["results"] if row["id"] == check_id)

    def remove_check(self, check_id):
        self.plan["checks"] = [row for row in self.plan["checks"] if row["id"] != check_id]
        self.report["results"].remove(self.result(check_id))

    def expand_plan(self, mode="audit"):
        self.plan["mode"] = mode
        template = self.plan["checks"][0]
        for group, (rule, evidence) in EXPANDED_CHECKS.items():
            self.plan["checks"].append({
                **template,
                "id": group,
                "group": group,
                "subject": f"Project search {group} check",
                "rules": [rule] if rule else [],
            })
            if evidence:
                self.report["results"].append({"id": group, "status": "checked", "evidence": evidence})
            else:
                self.report["results"].append({
                    "id": group, "status": "na",
                    "reason": "Opening Filters and changing status trigger immediate browser updates without animated transitions.",
                })

        anti_slop = (REFERENCE_DIR / "anti-slop.md").read_text(encoding="utf-8")
        for check_id, label, canonical in re.findall(r"^\| (SLOP-\d{2}) ([^|]+) \| ([^|]+) \|", anti_slop, re.M):
            if check_id == "SLOP-01":
                continue
            case_id = check_id.lower()
            self.plan["checks"].append({
                **template, "id": case_id, "group": "anti-slop", "subject": label.strip(),
                "rules": [check_id, canonical],
            })
            self.report["results"].append({
                "id": case_id, "status": "checked",
                "evidence": f"Synthetic coverage test for {label.strip()} in the Project search panel and its filter menu.",
            })

        if mode == "deep":
            used = {rule for check in self.plan["checks"] for rule in check["rules"]}
            self.plan["exclusions"] = []
            for reference in sorted(REFERENCE_DIR.glob("*.md")):
                rules = set(re.findall(r"^### ([A-Z][A-Z0-9]*-\d{2}) — ", reference.read_text(encoding="utf-8"), re.M))
                if uncovered := sorted(rules - used):
                    self.plan["exclusions"].append({
                        "rules": uncovered,
                        "reason": f"Synthetic exclusion from the {reference.stem} reference to exercise rule accounting.",
                    })
            self.report["review"] = {
                "reviewer": "second-auditor",
                "evidence": "Compared the inventory with the HTML disclosure and result states. Repeated the Atlas filter recovery in Chromium.",
                "missing": [],
            }

    def test_quick_example_reports_findings_but_completes_coverage(self):
        output = self.run_cli([EXAMPLE / "plan.json", EXAMPLE / "report.json"], status="COMPLETE")
        self.assertEqual(output["coverage"]["screens"]["covered"], 1)
        self.assertEqual(output["coverage"]["groups"]["ux"]["issue"], 1)
        self.assertEqual(output["coverage"]["groups"]["ui"]["issue"], 1)
        self.assertEqual(output["coverage"]["groups"]["states"]["checked"], 2)

    def test_read_only_inputs_work_over_stdin(self):
        self.validate("COMPLETE", stdin=True)
        data = json.dumps({"plan": self.plan, "report": self.report})
        self.run_cli(["-"], data=data, status="COMPLETE")

    def test_missing_state_result_is_partial(self):
        self.report["results"].remove(self.result("state-no-match"))
        output = self.validate("PARTIAL")
        self.assertEqual(output["coverage"]["groups"]["states"]["missing"], 1)

    def test_unverified_state_is_partial(self):
        row = self.result("state-no-match")
        row.pop("evidence")
        row.update(status="unverified", reason="Keyboard control of the browser was unavailable.")
        output = self.validate("PARTIAL")
        self.assertEqual(output["coverage"]["groups"]["states"]["unverified"], 1)

    def test_missing_group_and_screen_are_partial(self):
        self.expand_plan()
        self.remove_check("accessibility")
        self.plan["inventory"].append({"id": "settings", "source": "Sidebar settings route in the application shell."})
        output = self.validate("PARTIAL")
        self.assertEqual(output["coverage"]["screens"]["covered"], 0)
        self.assertEqual(output["coverage"]["screens"]["total"], 2)

    def test_unplanned_screen_checks_do_not_count(self):
        self.plan["checks"][0]["screen"] = "unknown-screen"
        self.validate("PARTIAL")

    def test_result_for_unknown_check_is_partial(self):
        self.report["results"].append({
            "id": "unknown-component", "status": "checked",
            "evidence": "A result exists here without a planned check to place it in the inventory.",
        })
        self.validate("PARTIAL")

    def test_duplicate_check_or_result_is_invalid(self):
        self.plan["checks"].append(deepcopy(self.plan["checks"][0]))
        self.validate("INVALID")
        self.plan["checks"].pop()
        self.report["results"].append(deepcopy(self.report["results"][0]))
        self.validate("INVALID")

    def test_bad_json_is_invalid(self):
        self.run_cli(["-"], data='{"plan":', status="INVALID")

    def test_evidence_and_finding_are_required(self):
        for test_value in ("", "Looks good"):
            with self.subTest(evidence=test_value):
                self.result("state-no-match")["evidence"] = test_value
                self.validate("PARTIAL")
        self.result("state-no-match")["evidence"] = "Orion hid the Atlas row and returned zero projects in #count."
        self.result("ui-empty-contrast").pop("finding")
        self.validate("PARTIAL")

    def test_na_requires_rationale(self):
        self.expand_plan()
        self.result("motion").pop("reason")
        self.validate("PARTIAL")

    def test_unknown_rule_is_invalid(self):
        self.plan["checks"][-1]["rules"] = ["UNKNOWN-99"]
        self.validate("INVALID")

    def test_audit_requires_all_anti_slop_items(self):
        self.expand_plan()
        self.validate("COMPLETE")
        self.remove_check("slop-17")
        self.validate("PARTIAL")

    def test_reported_fix_requires_new_verification(self):
        self.report["fixes"] = [{"finding": "1", "evidence": self.result("ui-empty-contrast")["evidence"]}]
        self.validate("PARTIAL")
        self.report["fixes"][0]["evidence"] = (
            "Reloaded examples/after.html in Chromium at 1280 × 720 CSS pixels. "
            "#empty-message is 14 px in #475569 on the white panel, with a measured contrast ratio of 7.58:1."
        )
        output = self.validate("COMPLETE")
        self.assertEqual(output["coverage"]["fixes"]["covered"], 1)

    def test_deep_needs_independent_review_and_accounted_rules(self):
        self.expand_plan("deep")
        self.validate("COMPLETE")
        review = self.report.pop("review")
        self.validate("PARTIAL")
        self.report["review"] = {**review, "reviewer": self.report["author"]}
        self.validate("PARTIAL")
        self.report["review"] = {**review, "missing": ["Screen reader announcements remain unverified."]}
        self.validate("PARTIAL")
        self.report["review"] = review
        self.plan["exclusions"][0]["rules"].pop()
        self.validate("PARTIAL")


if __name__ == "__main__":
    unittest.main()
