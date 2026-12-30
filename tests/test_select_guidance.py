import re
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

SKILL = Path(__file__).resolve().parents[1] / "designed"
SELECTOR = SKILL / "scripts" / "select-guidance.py"
RECIPE_NAMES = (
    "dashboard", "login", "signup", "cart", "checkout", "search", "settings",
    "calendar", "table", "navigation", "form", "upload", "media", "ai-chat",
    "notifications", "onboarding",
)


class SelectGuidanceTest(unittest.TestCase):
    def select(self, *args, cwd=None):
        return subprocess.run([sys.executable, str(SELECTOR), *args], cwd=cwd,
                              capture_output=True, text=True, timeout=10)

    def test_lists_expected_recipes(self):
        result = self.select("--list")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(tuple(result.stdout.splitlines()), RECIPE_NAMES)

    def test_prints_only_selected_recipes_and_unique_canonical_rules(self):
        with TemporaryDirectory() as project:
            result = self.select("--mode", "create", "--platform", "web", "search",
                                 "dashboard", "search", "--rule", "FILTER-01", cwd=project)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.count("\n## Search\n"), 1)
        self.assertIn("\n## Dashboard\n", result.stdout)
        self.assertIn("\n## Web and hybrid surfaces\n", result.stdout)
        self.assertNotIn("\n## Login\n", result.stdout)
        self.assertNotIn("\n## iOS\n", result.stdout)
        rule_ids = re.findall(r"^### ([\w-]+) — ", result.stdout, re.MULTILINE)
        self.assertEqual(len(rule_ids), len(set(rule_ids)))
        self.assertEqual(set(rule_ids), {
            "SCREEN-01", "SCREEN-02", "SCREEN-03", "SCREEN-07", "UX-09", "BADGE-01",
            "SEARCH-01", "SEARCH-02", "FILTER-01", "PAGE-01", "UX-02", "UX-04", "UX-05",
            "OVERVIEW-01", "DASH-01", "DASH-02", "DASH-07", "DASH-08",
        })
        canonical = (SKILL / "references" / "controls.md").read_text(encoding="utf-8")
        filter_block = canonical[canonical.index("### FILTER-01"):canonical.index("### TREE-01")].strip()
        self.assertIn(filter_block, result.stdout)

    def test_combines_hybrid_platforms_without_repeating_foundations(self):
        result = self.select("--mode", "improve", "--platform", "hybrid",
                             "--platform", "ios", "--platform", "ipados", "navigation")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(result.stdout.count("\n## Apple foundations\n"), 1)
        for title in ("Web and hybrid surfaces", "iOS", "iPadOS", "Navigation"):
            self.assertIn(f"\n## {title}\n", result.stdout)
        self.assertNotIn("\n## Android foundations\n", result.stdout)

    def test_selects_mode_or_explicit_rule_without_a_recipe(self):
        audit = self.select("--mode", "audit")
        self.assertEqual(audit.returncode, 0, audit.stderr)
        for rule in ("UX-02", "UX-04", "UX-05", "UX-06", "SCREEN-02"):
            self.assertIn(f"### {rule} —", audit.stdout)
        self.assertNotIn("# Selected recipes", audit.stdout)
        result = self.select("--rule", "SYSTEM-04")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("### SYSTEM-04 —", result.stdout)
        self.assertNotIn("### SYSTEM-01 —", result.stdout)

    def test_routes_motion_patterns_to_unique_rules(self):
        for pattern, motion_rule in (
            ("scroll", "MOTION-01"),
            ("navigation", "MOTION-02"),
            ("shared-element", "MOTION-03"),
            ("cards", "MOTION-04"),
        ):
            with self.subTest(pattern=pattern):
                result = self.select("--motion", pattern)
                self.assertEqual(result.returncode, 0, result.stderr)
                rule_ids = re.findall(r"^### ([\w-]+) — ", result.stdout, re.MULTILINE)
                self.assertEqual(rule_ids, ["SCREEN-08", motion_rule])
                self.assertIn("## motion.md", result.stdout)

    def test_motion_rules_follow_scope_across_create_improve_and_audit(self):
        for mode in ("create", "improve", "audit"):
            with self.subTest(mode=mode):
                static = self.select("--mode", mode, "--platform", "web", "navigation")
                self.assertEqual(static.returncode, 0, static.stderr)
                self.assertNotIn("## motion.md", static.stdout)
                result = self.select("--mode", mode, "--platform", "web", "navigation",
                                     "--motion", "navigation", "--motion", "scroll",
                                     "--motion", "navigation", "--rule", "MOTION-02")
                self.assertEqual(result.returncode, 0, result.stderr)
                for rule_id in ("SCREEN-08", "MOTION-01", "MOTION-02"):
                    self.assertEqual(result.stdout.count(f"### {rule_id} — "), 1)
                self.assertNotIn("### MOTION-03 — ", result.stdout)
                self.assertNotIn("### MOTION-04 — ", result.stdout)

    def test_motion_rules_use_canonical_fields_for_design_and_verification(self):
        for stage, mode, field in (("designer", "create", "Do"), ("final", "improve", "Verify")):
            with self.subTest(stage=stage):
                result = self.select("--mode", mode, "--stage", stage, "--motion", "cards")
                self.assertEqual(result.returncode, 0, result.stderr)
                motion_output = result.stdout.split("### MOTION-04 — ", 1)[1].split("\n## ", 1)[0]
                fields = re.findall(r"^- \*\*(When|Avoid|Do|Verify)\*\* — ",
                                    motion_output, re.MULTILINE)
                self.assertEqual(fields, [field])

    def test_create_and_improve_include_core_d15_guards_without_a_recipe(self):
        for mode in ("create", "improve"):
            with self.subTest(mode=mode):
                result = self.select("--mode", mode)
                self.assertEqual(result.returncode, 0, result.stderr)
                for guard in ("Duplicate choices", "Reset and derived values", "One status per context"):
                    self.assertEqual(result.stdout.count(f"**{guard}**"), 1)

    def test_improve_loads_decision_outcome_and_identity_rules_once(self):
        result = self.select("--mode", "improve", "form", "checkout", "table", "--rule", "UX-02")
        self.assertEqual(result.returncode, 0, result.stderr)
        for rule_id in ("UX-02", "UX-04", "UX-05", "SCREEN-01", "SCREEN-07"):
            self.assertEqual(result.stdout.count(f"### {rule_id} — "), 1)
        self.assertIn("**Dependent choices**", result.stdout)
        self.assertIn("**Action after saving**", result.stdout)

    def test_stages_load_their_procedure_and_compact_canonical_fields(self):
        cases = (
            ("designer", "## Designer", "**Build**", ("Do",)),
            ("critic", "## Critic", None, ("When", "Avoid")),
            ("revision", "## Revision", "**Exercise**", ("Verify",)),
        )
        for mode in ("create", "improve"):
            for stage, heading, recipe_field, rule_fields in cases:
                with self.subTest(mode=mode, stage=stage):
                    result = self.select("--mode", mode, "--stage", stage, "--platform", "web",
                                         "form", "form", "--rule", "SCREEN-01")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertIn(f"\n{heading}\n", result.stdout)
                    self.assertIn("\n## Web and hybrid surfaces\n", result.stdout)
                    for other_heading in ("## Designer", "## Critic", "## Revision"):
                        if other_heading != heading:
                            self.assertNotIn(f"\n{other_heading}\n", result.stdout)
                    fields = re.findall(r"^- \*\*(Build|Exercise)\*\* — ",
                                        result.stdout, re.MULTILINE)
                    self.assertEqual(fields, [recipe_field.strip("*")] if recipe_field else [])
                    self.assertEqual(result.stdout.count("### SCREEN-01 — "), 1)
                    canonical = (SKILL / "references" / "screen.md").read_text(encoding="utf-8")
                    for field in ("When", "Avoid", "Do", "Verify"):
                        prefix = f"- **{field}** — "
                        text = canonical.split("### SCREEN-01 — ", 1)[1]
                        self.assertEqual(prefix in result.stdout, field in rule_fields)
                        if field in rule_fields:
                            line = next(line for line in text.splitlines() if line.startswith(prefix))
                            self.assertIn(line, result.stdout)

    def test_list_and_other_modes_have_no_stage_workflow(self):
        for options in ((), ("--mode", "audit"), ("--mode", "persona"),
                        ("--mode", "create", "--list")):
            with self.subTest(options=options):
                result = self.select(*options, "--stage", "critic")
                self.assertEqual(result.returncode, 2, result.stderr)
                self.assertIn("--stage requires --mode create or --mode improve", result.stderr)
                self.assertEqual(result.stdout, "")
        audit = self.select("--mode", "audit")
        self.assertNotIn("## Critic", audit.stdout)
        self.assertIn("# Canonical rules\n", audit.stdout)

    def test_designer_prints_one_composition_and_evidence_based_critic_decision(self):
        result = self.select("--mode", "create", "--stage", "designer", "table")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Start with one strong composition", result.stdout)
        self.assertIn("when the user requests alternatives or a specific uncertainty", result.stdout)
        self.assertLess(result.stdout.index("### First render"),
                        result.stdout.index("### Decide whether to involve a critic"))
        self.assertIn("Record **Invoked** with the relevant state", result.stdout)
        self.assertIn("Record **Skipped** when the inspected evidence", result.stdout)
        self.assertIn("In either case, run the [final visual review]", result.stdout)
        self.assertEqual(result.stdout.count("### SCREEN-01 — "), 1)
        self.assertIn("Keep frequent item actions close", result.stdout)

    def test_revision_prints_rendered_reflow_and_density_checks(self):
        result = self.select("--mode", "improve", "--stage", "revision", "table")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("the chosen direction, any material composition tradeoff, the critic decision",
                      result.stdout)
        self.assertEqual(result.stdout.count("### SCREEN-02 — "), 1)
        self.assertIn("Follow the rendered reading and focus order", result.stdout)
        self.assertIn("the number of distinguishable records", result.stdout)

    def test_stage_hierarchy_details_come_once_from_canonical_rules(self):
        screen = (SKILL / "references" / "screen.md").read_text(encoding="utf-8")
        details = ("Hierarchy by state", "Visual subtraction", "Dominant visual cues", "Type scale")
        cases = {
            "designer": {"Hierarchy by state", "Visual subtraction", "Type scale"},
            "critic": {"Dominant visual cues", "Visual subtraction", "Type scale"},
            "revision": set(),
        }
        for stage, expected in cases.items():
            with self.subTest(stage=stage):
                result = self.select("--mode", "improve", "--stage", stage, "table", "--rule", "SCREEN-01")
                self.assertEqual(result.returncode, 0, result.stderr)
                for detail in details:
                    field = f"- **{detail}** — "
                    line = next(line.strip() for line in screen.splitlines() if line.strip().startswith(field))
                    self.assertEqual(result.stdout.count(line), int(detail in expected))
                self.assertNotIn("**Typeface checks**", result.stdout)

    def test_critic_records_first_read_before_comparing_or_revealing_versions(self):
        result = self.select("--mode", "improve", "--stage", "critic")
        self.assertEqual(result.returncode, 0, result.stderr)
        guidance = result.stdout
        self.assertLess(guidance.index("before comparison or discussion"),
                        guidance.index("When comparing available versions"))
        self.assertLess(guidance.index("Use neutral variant labels"),
                        guidance.index("before revealing version identities"))
        self.assertIn("label the fallback a self-review", guidance)

    def test_compact_stages_load_task_priorities_and_surface_checks_without_recipes(self):
        details = {
            "screen.md": ("Priority under compression", "Measure task placement", "Competing actions"),
            "rules.md": ("Component choice", "Accent edges", "Selection cues"),
        }
        for mode in ("create", "improve"):
            for stage in ("designer", "critic", "revision"):
                with self.subTest(mode=mode, stage=stage):
                    result = self.select("--mode", mode, "--stage", stage, "--rule", "CHOICE-02")
                    self.assertEqual(result.returncode, 0, result.stderr)
                    self.assertEqual(result.stdout.count("### CHOICE-02 — "), 1)
                    for filename, names in details.items():
                        source = (SKILL / "references" / filename).read_text(encoding="utf-8")
                        for name in names:
                            prefix = f"- **{name}** — "
                            line = next(line.strip() for line in source.splitlines()
                                        if line.strip().startswith(prefix))
                            self.assertEqual(result.stdout.count(line), 1)

    def test_designer_requires_render_evidence_for_critic_even_if_tasks_succeed(self):
        result = self.select("--mode", "improve", "--stage", "designer")
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertIn("Successful task execution can coexist with material visual risks", result.stdout)
        self.assertIn("decision context lost on mobile", result.stdout)
        self.assertIn("Tie the decision to an actual render or task observation", result.stdout)

    def test_revision_includes_the_canonical_final_anti_slop_review(self):
        source = (SKILL / "references" / "anti-slop.md").read_text(encoding="utf-8")
        heading = "## Final review for Create and Improve"
        final_review = source[source.index(heading):].strip()
        for mode in ("create", "improve"):
            result = self.select("--mode", mode, "--stage", "revision")
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertIn(final_review, result.stdout)

    def test_revision_includes_outcome_and_matched_visual_checks(self):
        for mode in ("create", "improve"):
            with self.subTest(mode=mode):
                result = self.select("--mode", mode, "--stage", "revision")
                self.assertEqual(result.returncode, 0, result.stderr)
                for name, heading in (("create-improve.md", "Verify observable behavior"),
                                      ("design-stages.md", "Final visual review")):
                    source = (SKILL / "references" / name).read_text(encoding="utf-8")
                    canonical = source[source.index(f"## {heading}\n"):].strip()
                    self.assertEqual(result.stdout.count(canonical), 1)

    def test_final_stage_includes_independent_review_and_scoped_rollback(self):
        for mode in ("create", "improve"):
            with self.subTest(mode=mode):
                result = self.select("--mode", mode, "--stage", "final", "--platform", "web", "table")
                self.assertEqual(result.returncode, 0, result.stderr)
                self.assertEqual(result.stdout.count("\n## Final visual review\n"), 1)
                self.assertIn("the earlier critic was skipped", result.stdout)
                self.assertIn("run a scoped visual rollback", result.stdout)
                self.assertIn("## Final review for Create and Improve", result.stdout)
                self.assertIn("## Verify observable behavior", result.stdout)
                self.assertNotIn("\n## Critic\n", result.stdout)

    def test_invalid_arguments_return_actionable_nonzero_error(self):
        for args, error in [
            ((), "provide a recipe, mode, platform, rule or motion pattern"),
            (("missing",), "unknown recipe 'missing'"),
            (("--rule", "MISSING-99"), "unknown canonical rule 'MISSING-99'"),
            (("--platform", "unsupported"), "invalid choice"),
            (("--motion", "unsupported"), "invalid choice"),
        ]:
            with self.subTest(args=args):
                result = self.select(*args)
                self.assertEqual(result.returncode, 2)
                self.assertIn(error, result.stderr)
                self.assertEqual(result.stdout, "")


if __name__ == "__main__":
    unittest.main()
