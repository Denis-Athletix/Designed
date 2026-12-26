"""Exercise the packaged two-pass script and the report validator together."""

import json
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest


COMBINER = Path(__file__).resolve().parents[1] / "designed/scripts/reconcile-screenshots.py"


def finding(**overrides):
    return {
        "title": "Download link blends into the paragraph",
        "evidence_basis": "observed_ui",
        "priority": "medium",
        "condition": "Completed export on desktop",
        "rule": "SCREEN-01",
        "cause": "The report link has the same treatment as surrounding text.",
        "evidence": "The known link label and neighboring text have the same color and weight.",
        "impact": "Readers can overlook the report download.",
        "recommendation": "Underline the download link.",
        "addresses_cause": "A persistent shape cue distinguishes the target.",
        "verification": "Find and follow the report link from the completed export.",
        **overrides,
    }


def review(*findings):
    return {
        "coverage": "One desktop screenshot of the completed export.",
        "visual_direction": "Preserve the compact export summary. Use targeted polish.",
        "findings": findings,
    }


def competition(**overrides):
    return finding(
        title="The summary competes with the primary action",
        cause="The account summary and the continue button have equally saturated backgrounds.",
        evidence="The balance panel and Continue button both use saturated blue fill.",
        impact="The user must scan past the balance panel to find the next action.",
        identity={
            "surface": "account-setup",
            "state": "summary",
            "elements": ["balance-panel", "continue-action"],
            "failure": "visual-competition",
        },
        task_impact="primary",
        recommendation="Use a neutral background for the balance panel and keep the Continue fill.",
        addresses_cause="The action becomes the stronger color cue in the summary.",
        verification="Compare the panel and action color at the original capture size.",
        fix_changes=["visual_hierarchy"],
        **overrides,
    )


class ScreenshotReconciliationTests(unittest.TestCase):
    def run_review(self, guided, independent, error=None, *, same_capture=False):
        with TemporaryDirectory() as directory:
            root = Path(directory)
            guided_path = root / "guided.json"
            independent_path = root / "independent.json"
            output = root / "output"
            guided_path.write_text(json.dumps(guided), encoding="utf-8")
            independent_path.write_text(json.dumps(independent), encoding="utf-8")
            command = [sys.executable, COMBINER, guided_path, independent_path, output]
            if same_capture:
                command.append("--same-capture")
            result = subprocess.run(command, capture_output=True, text=True, timeout=10)
            self.assertEqual(result.returncode, 1 if error else 0, result.stderr)
            if error:
                self.assertIn(error, result.stderr)
                self.assertFalse(output.exists())
                return None
            self.assertIn("Validated", result.stdout)
            return {
                **{file.stem: json.loads(file.read_text(encoding="utf-8")) for file in output.glob("*.json")},
                "report": (output / "report.md").read_text(encoding="utf-8"),
            }

    def test_empty_review_still_reports_partial_runtime_coverage(self):
        result = self.run_review(review(), review())
        self.assertEqual(result["projection"], {"findings": [], "risks": []})
        self.assertIn("Runtime.** Unverified", result["report"])

    def test_merge_joins_paraphrases_with_key_and_preserves_the_second_observation(self):
        key = "export-result/download-link/indistinguishable-from-text"
        guided = finding(merge_key=key)
        independent = finding(
            merge_key=key,
            cause="The download target looks like ordinary copy.",
            evidence="The capture gives the text link no persistent affordance.",
        )
        result = self.run_review(review(guided), review(independent))
        self.assertEqual(len(result["projection"]["findings"]), 1)
        self.assertEqual(len(result["candidates"]["findings"]), 2)
        self.assertIn(independent["evidence"], result["report"])
        self.assertIn(independent["evidence"], result["projection"]["findings"][0]["evidence"])
        decisions = result["reconciliation"]["findings"]
        self.assertEqual(decisions[1]["merged_into"], "G-1")

    def test_same_cue_in_different_states_or_evidence_bases_remains_separate(self):
        key = "export-result/download-link/indistinguishable-from-text"
        result = self.run_review(
            review(finding(merge_key=key)),
            review(
                finding(condition="Completed export on mobile", merge_key=""),
                finding(
                    merge_key=key,
                    evidence_basis="potential_ux",
                    conditional_context="If users must download the result from this screen.",
                ),
            ),
        )
        self.assertEqual(len(result["projection"]["findings"]), 2)
        self.assertEqual(len(result["projection"]["risks"]), 1)

    def test_unkeyed_same_condition_and_cause_merge_after_normalization(self):
        result = self.run_review(
            review(finding()),
            review(finding(condition=" completed EXPORT on  desktop ")),
        )
        self.assertEqual(len(result["projection"]["findings"]), 1)

    def test_structured_identity_merges_paraphrases_with_different_keys(self):
        guided = competition()
        guided["merge_key"] = "setup/balance-panel/equal-color-weight"
        independent = {
            **guided,
            "cause": "The balance grabs as much attention as the path forward.",
            "condition": "Summary before finishing setup.",
            "evidence": "The two strongest color blocks are a balance and the next step.",
            "merge_key": "summary/continue-button/weak-hierarchy",
            "identity": {
                **guided["identity"], "elements": ["continue-cta", "account-balance-panel"],
                "failure": "competing-emphasis",
            },
        }
        result = self.run_review(review(guided), review(independent))
        self.assertEqual(len(result["projection"]["findings"]), 1)
        self.assertIn(independent["evidence"], result["projection"]["findings"][0]["evidence"])

    def test_same_legacy_key_cannot_override_conflicting_conditions_or_roles(self):
        guided = competition(merge_key="setup/continue-action/competing-emphasis")
        different_state = {**guided, "identity": {**guided["identity"], "state": "completed"}}
        different_peer = {
            **guided,
            "identity": {**guided["identity"], "elements": ["security-panel", "continue-action"]},
        }
        renamed_surface = {**guided, "identity": {**guided["identity"], "surface": "account-enrolment"}}
        result = self.run_review(review(guided), review(different_state, different_peer, renamed_surface))
        self.assertEqual(len(result["projection"]["findings"]), 3)
        self.assertIn({
            "id": "P-3", "disposition": "merged", "merged_into": "G-1",
            "reason": "Matched evidence basis and recorded cause identity.",
        }, result["reconciliation"]["findings"])

    def test_single_capture_paraphrases_require_cross_review_evidence_and_corrective_targets(self):
        left = finding(
            condition="Priority chart beside the issue list.",
            cause="The legend leaves one marker undefined.",
            evidence="The status legend beside the chart marks has no label for the hollow diamond.",
            recommendation="Add a hollow diamond label to the status legend.",
            merge_key="summary/legend/missing-label",
        )
        right = finding(
            condition="Issue dashboard with the severity graph.",
            cause="The graph does not explain what the hollow marker means.",
            evidence="Hollow diamond chart marks appear, but the legend does not name their status.",
            recommendation="Include a hollow diamond key in the chart legend.",
            merge_key="dashboard/severity-mark/chart-key-gap",
        )
        default = self.run_review(review(left), review(right))
        self.assertEqual(len(default["projection"]["findings"]), 2)
        same_capture = self.run_review(review(left), review(right), same_capture=True)
        self.assertEqual(len(same_capture["projection"]["findings"]), 1)
        self.assertIn(right["evidence"], same_capture["report"])
        same_source = self.run_review(review(left, right), review(), same_capture=True)
        self.assertEqual(len(same_source["projection"]["findings"]), 2)

    def test_single_capture_paraphrases_keep_conflicting_numbers_directions_or_targets(self):
        left = finding(
            cause="The default marker is hard to decode.",
            evidence="The chart shows 10 hollow diamond markers without a status legend.",
            recommendation="Add a hollow diamond label above the status legend.",
        )
        examples = (
            {"evidence": "The chart shows 20 hollow diamond markers without a status legend."},
            {"recommendation": "Add a hollow diamond label below the status legend."},
            {"recommendation": "Remove the hollow diamond label above the status legend."},
            {"recommendation": "Add a filled diamond label above the status legend."},
        )
        for override in examples:
            with self.subTest(override=override):
                right = {**left, "cause": "The plotted marker is ambiguous.", **override}
                result = self.run_review(review(left), review(right), same_capture=True)
                self.assertEqual(len(result["projection"]["findings"]), 2)

    def test_primary_hierarchy_precedes_polish_at_equal_severity(self):
        polish = finding(task_impact="polish")
        hierarchy = competition()
        result = self.run_review(review(polish), review(hierarchy))
        self.assertEqual(result["projection"]["findings"][0]["fix"], hierarchy["recommendation"])
        self.assertIn("## Overall priority\n\n- Finding 1. The summary competes", result["report"])

    def test_copy_only_proposal_is_withheld_without_dropping_the_finding(self):
        issue = {**competition(), "recommendation": "Rename the button to Next step.", "fix_changes": ["copy"]}
        result = self.run_review(review(issue), review())
        decision = result["reconciliation"]["findings"][0]
        self.assertEqual(decision["fix_status"], "needs_revision")
        self.assertNotIn(issue["recommendation"], result["report"])
        self.assertIn("Fix needs revision", result["report"])
        self.assertIn(issue["evidence"], result["report"])

    def test_cause_aligned_proposal_can_come_from_a_merged_candidate(self):
        aligned = competition()
        copy = {**aligned, "recommendation": "Rename the button to Next step.", "fix_changes": ["copy"]}
        result = self.run_review(review(copy), review(aligned))
        decision = result["reconciliation"]["findings"][0]
        self.assertEqual(decision["fix_from"], "P-1")
        self.assertEqual(result["projection"]["findings"][0]["fix"], aligned["recommendation"])
        self.assertNotIn(copy["recommendation"], result["report"])

    def test_observed_candidate_accepts_blank_conditional_context(self):
        result = self.run_review(review(finding(conditional_context="")), review())
        self.assertEqual(len(result["projection"]["findings"]), 1)

    def test_priority_spans_sections_and_does_not_promote_a_note(self):
        low = finding(title="Export metadata wraps", priority="low", cause="The file type wraps.")
        high = finding(
            title="Report location is missing",
            priority="high",
            evidence_basis="observed_ux",
            cause="The confirmation omits the destination.",
            recommendation="Show the saved report destination in the confirmation.",
        )
        note = finding(
            title="Destination permissions require a runtime check",
            priority="note",
            evidence_basis="potential_ux",
            conditional_context="If a delegated exporter cannot open the report.",
            impact="The capture has no evidence of delegated access.",
        )
        result = self.run_review(review(low), review(high, note))
        self.assertEqual(result["projection"]["findings"][0]["fix"], high["recommendation"])
        self.assertEqual(result["projection"]["risks"], [])
        self.assertEqual(result["reconciliation"]["findings"][-1]["disposition"], "check_note")
        self.assertIn("## Overall priority\n\n- Finding 1. Report location is missing", result["report"])
        self.assertIn("## Check notes\n\n### Destination permissions", result["report"])

    def test_malformed_risk_cannot_create_a_validated_partial_report(self):
        self.run_review(
            review(finding(evidence_basis="potential_ux")),
            review(),
            error="conditional_context must contain text",
        )

    def test_confirmed_visible_problem_cannot_be_dispositioned_as_note(self):
        self.run_review(review(finding(priority="note")), review(), error="only mark a potential UX risk")


if __name__ == "__main__":
    unittest.main()
