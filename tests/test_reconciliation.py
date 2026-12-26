"""Exercise the reconciliation validator through the installed CLI contract."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


VALIDATOR = Path(__file__).resolve().parents[1] / "designed/scripts/validate-reconciliation.py"


def candidate(finding_id, basis="observed_ui"):
    return {
        "id": finding_id,
        "evidence_basis": basis,
        "condition": "Results view at 320 CSS pixels.",
        "rule": "SCREEN-02",
        "cause": "Fixed column width exceeds the available space.",
        "evidence": "Capture 2 shows the last line clipped at the column boundary.",
    }


def retained(finding_id):
    return {
        "id": finding_id,
        "disposition": "retained",
        "recommendation": "Allow the column to shrink and its text to wrap.",
        "addresses_cause": "The column can fit the space available.",
        "verification": "At 320 CSS pixels, inspect the complete last line.",
    }


class ReconciliationTests(unittest.TestCase):
    def run_cli(self, candidates, decisions, report, error=None):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            candidate_path = root / "candidates.json"
            decision_path = root / "decisions.json"
            report_path = root / "report.md"
            candidate_path.write_text(json.dumps({"findings": candidates}), encoding="utf-8")
            decision_path.write_text(json.dumps({"findings": decisions}), encoding="utf-8")
            report_path.write_text(report, encoding="utf-8")
            result = subprocess.run(
                [sys.executable, VALIDATOR, candidate_path, decision_path, report_path],
                capture_output=True, text=True, timeout=10,
            )
        self.assertEqual(result.returncode, 1 if error else 0, result.stderr)
        if error:
            self.assertIn(error, result.stderr)
        return result.stdout

    def test_empty_inventory(self):
        self.assertIn("0 candidates", self.run_cli([], [], "# Report\n"))

    def test_passes_with_merges_rejection_and_conditional_recommendation(self):
        candidates = [candidate(f"F{index}") for index in range(1, 5)]
        candidates += [candidate("F5", "potential_ux"), candidate("F6", "observed_ux")]
        decisions = [
            retained("F1"),
            {"id": "F2", "disposition": "merged", "merged_into": "F1"},
            {"id": "F3", "disposition": "merged", "merged_into": "F1"},
            {
                "id": "F4",
                "disposition": "rejected",
                "counterevidence": {
                    "evidence": "Capture 2 without the annotation overlay shows the complete text.",
                    "reason": "The visible cutoff was the overlay edge, independent of column width.",
                },
            },
            {**retained("F5"), "conditional_context": "Check whether users must compare these rows."},
            retained("F6"),
        ]
        report = (
            "## UI findings\n\n### 1. Last line clipped [F1]\n\n"
            "The fixed-width column clips the result. Allow it to wrap. Recheck at 320 pixels.\n\n"
            "## UX findings\n\n### 2. Completion unavailable [F6]\n\n"
            "The clipped text conceals the remaining step. Recheck the complete task after resizing.\n\n"
            "## Significant UX risks\n\n### Slower comparison [F5]\n\n"
            "Recheck comparison time if users need to compare these rows.\n"
        )
        self.assertIn("6 candidates and 3 retained findings",
                      self.run_cli(candidates, decisions, report))

    def test_loss_of_decision_and_loss_from_report(self):
        candidates = [candidate("F1"), candidate("F10")]
        report = "## UI findings\n\n### 1. Clipped text [F10]\n\nSee also [F1].\n"
        self.run_cli(candidates, [retained("F10")], report, "Missing decision for candidate F1.")
        self.run_cli(candidates, [retained("F1"), retained("F10")], report,
                     "Retained finding F1 is missing from the report.")

    def test_report_has_no_finding_limit(self):
        candidates = [candidate(f"F{index}") for index in range(1, 7)]
        decisions = [retained(row["id"]) for row in candidates]
        summary = "## UI findings\n" + "".join(
            f"### {index}. Layout defect [F{index}]\nThe last line clips.\n"
            for index in range(1, 6)
        )
        self.run_cli(candidates, decisions, summary, "Retained finding F6 is missing from the report.")
        self.assertIn("6 candidates and 6 retained findings", self.run_cli(
            candidates, decisions, summary + "### 6. Layout defect [F6]\nThe last line clips.\n",
        ))

    def test_rejection_requires_specific_counterevidence_fields(self):
        decision = {
            "id": "F1", "disposition": "rejected",
            "counterevidence": {"evidence": "Capture 6", "reason": " "},
        }
        self.run_cli([candidate("F1")], [decision], "", "counterevidence.reason must contain text.")

    def test_merge_cannot_change_evidence_basis(self):
        decisions = [retained("F1"), {"id": "F2", "disposition": "merged", "merged_into": "F1"}]
        self.run_cli([candidate("F1"), candidate("F2", "observed_ux")], decisions,
                     "## UI findings\n### 1. Clipped text [F1]\n",
                     "F2 must share the cause and evidence basis of F1.")

    def test_retained_item_requires_cause_alignment(self):
        decision = retained("F1")
        del decision["addresses_cause"]
        self.run_cli([candidate("F1")], [decision], "## UI findings\n### 1. Clipped text [F1]\n",
                     "Decision F1.addresses_cause must contain text.")

    def test_visual_competition_cannot_validate_a_copy_only_recommendation(self):
        row = candidate("F1")
        row["identity"] = {
            "surface": "summary", "state": "loaded",
            "elements": ["primary-action", "secondary-action"], "failure": "equal-emphasis",
        }
        decision = {
            **retained("F1"),
            "recommendation": "Rename the primary action.",
            "addresses_cause": "The label describes the next step.",
            "fix_changes": ["copy"],
        }
        report = "## UI findings\n### 1. Competing actions [F1]\nBoth actions have the same fill.\n"
        self.run_cli([row], [decision], report, "Decision F1.fix_changes must address visual_hierarchy.")

    def test_potential_ux_requires_condition_and_separate_heading(self):
        row = candidate("F1", "potential_ux")
        decision = retained("F1")
        section = "## Significant UX risks\n"
        self.run_cli([row], [decision], section + "### Slower comparison [F1]\n",
                     "Decision F1.conditional_context must contain text.")
        decision["conditional_context"] = "If users compare the two result groups."
        self.run_cli([row], [decision], section + "### 1. Slower comparison [F1]\n",
                     "Report heading F1 has incorrect numbering for potential_ux.")
        self.run_cli([row], [decision], "## UI findings\n### 1. Slower comparison [F1]\n",
                     "Report heading F1 belongs under Significant UX risks.")

    def test_duplicate_headings_and_fenced_headings(self):
        section = "## UI findings\n"
        heading = "### 1. Clipped text [F1]\n"
        self.run_cli([candidate("F1")], [retained("F1")], section + heading * 2,
                     "Retained finding F1 has multiple report headings.")
        self.run_cli([candidate("F1")], [retained("F1")], section + "```md\n" + heading + "```\n",
                     "Retained finding F1 is missing from the report.")

    def test_retained_heading_requires_visible_body(self):
        report = (
            "## UI findings\n### 1. Layout defect [F1]\n\n"
            "<!-- Internal note -->\n```md\nAn unpublished note\n```\n"
            "## Coverage\nA separate paragraph.\n"
        )
        self.run_cli([candidate("F1")], [retained("F1")], report,
                     "Retained finding F1 has no visible report body.")

    def test_ui_and_ux_share_finding_numbers(self):
        report = (
            "## UI findings\n### 1. Layout defect [F1]\nThe last line clips.\n"
            "## UX findings\n### 1. Completion unavailable [F2]\nThe task stops at the result.\n"
        )
        self.run_cli([candidate("F1"), candidate("F2", "observed_ux")],
                     [retained("F1"), retained("F2")], report,
                     "Report headings F1 and F2 share finding number 1.")


if __name__ == "__main__":
    unittest.main()
