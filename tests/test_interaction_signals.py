"""Browser regressions for panel, onboarding, and hover review signals."""

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed" / "scripts" / "measure-web.cjs"


class InteractionSignalTests(unittest.TestCase):
    def run_web(self, target, *args):
        executable = os.environ.get("DESIGNED_CHROMIUM_EXECUTABLE")
        command = ["node", RUNNER, "--sizes", "420x600", *args]
        if executable:
            command.extend(["--executable", executable])
        return subprocess.run(command + [target], cwd=ROOT, capture_output=True, text=True, timeout=90)

    def measure(self, input_html, *args, comparison_html=None):
        with TemporaryDirectory(prefix="private-interaction-") as directory:
            fixture = Path(directory) / "fixture.html"
            fixture.write_text("<!doctype html><title>private-title</title>" + input_html, encoding="utf-8")
            if comparison_html is not None:
                comparison = Path(directory) / "comparison.html"
                comparison.write_text("<!doctype html>" + comparison_html, encoding="utf-8")
                args = (*args, "--compare-with", str(comparison))
            result = self.run_web(fixture, *args)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("private-", result.stdout)
        self.assertNotIn("primaryScrollOffsets", result.stdout)
        [run] = json.loads(result.stdout)["runs"]
        return run

    def test_sheet_header_checks_the_actual_scrolled_state(self):
        panels = "".join(f"""
        <section class="sheet {name}" role="dialog" aria-modal="true" aria-labelledby="{name}-title">
          <header><h2 id="{name}-title">private-dialog-title</h2><button aria-label="Close dialog">×</button></header>
          <div class="options">private-list</div>
        </section>
        """ for name in ("scrolled", "pinned", "initial"))
        run = self.measure("""
<style>
  .sheet { position: relative; width: 300px; height: 126px; overflow: auto; margin: 0 0 12px; }
  header { display: flex; align-items: center; gap: 20px; background: white; }
  h2 { margin: 0; }
  .options { height: 300px; }
  .pinned header { position: sticky; top: 0; }
</style>
""" + panels + """
<script>
  for (const sheet of document.querySelectorAll('.scrolled,.pinned')) sheet.scrollTop = 110;
</script>
""")
        findings = run["reviewSignals"]["sheetHeaderVisibility"]
        self.assertEqual({entry["kind"] for entry in findings}, {"title", "close"})
        self.assertEqual(len(findings), 2)
        self.assertTrue(all(entry["scrollTop"] >= 100 and entry["visibleFraction"] == 0 for entry in findings))

    def test_selected_option_in_open_scroll_region(self):
        run = self.measure("""
<style>
  [role=listbox] { height: 80px; width: 220px; overflow: auto; }
  [role=option] { height: 40px; }
</style>
<div role="listbox" aria-label="private-region">
  <div role="option" aria-selected="false">First</div>
  <div role="option" aria-selected="false">Second</div>
  <div role="option" aria-selected="false">Third</div>
  <div role="option" aria-selected="true">private-selected</div>
</div>
<div role="listbox" aria-label="private-verified">
  <div role="option" aria-selected="true">private-visible-selected</div>
  <div role="option" aria-selected="false">Second</div>
  <div role="option" aria-selected="false">Third</div>
</div>
""")
        [finding] = run["reviewSignals"]["selectedOptionVisibility"]
        self.assertEqual(finding["edge"], "below")
        self.assertEqual(finding["visibleFraction"], 0)

    def test_onboarding_slot_reports_sizing_and_preserves_primary_comparison(self):
        template = '<button id="private-next" style="width:{width}px;height:40px">Next</button>'
        first = template.format(width=88)
        run = self.measure(first, "--primary-selector", "#private-next", comparison_html=template.format(width=120))
        self.assertEqual(run["primaryActionComparison"]["status"], "stable")
        finding = run["reviewSignals"]["onboardingActionDrift"]
        self.assertEqual(finding["status"], "shifted")
        self.assertEqual(finding["delta"]["width"], 32)

        run = self.measure(first, "--primary-selector", "#private-next", comparison_html=first)
        self.assertEqual(run["reviewSignals"]["onboardingActionDrift"]["status"], "stable")

    def test_hover_distinguishes_a_moving_hit_target_and_inner_decoration(self):
        fixture = """
<style>
  button { margin: 40px; width: 100px; height: 48px; }
  .shift:hover { transform: translateX(18px); }
  .stable:hover span { display: block; transform: translateX(18px); }
</style>
<button id="private-moving" class="shift">Moving target</button>
<button id="private-stable" class="stable"><span>Child effect</span></button>
"""
        run = self.measure(fixture, "--hover-selector", "#private-moving")
        [finding] = run["reviewSignals"]["hoverTargetDrift"]
        self.assertEqual(finding["status"], "shifted")
        self.assertEqual(finding["delta"]["x"], 18)

        run = self.measure(fixture, "--hover-selector", "#private-stable")
        self.assertEqual(run["reviewSignals"]["hoverTargetDrift"], [])

    def test_hover_rejects_remote_pages(self):
        result = self.run_web("https://private.invalid", "--hover-selector", "button")
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("--hover-selector requires a local HTML fixture", result.stderr)
        self.assertNotIn("private.invalid", result.stderr)


if __name__ == "__main__":
    unittest.main()
