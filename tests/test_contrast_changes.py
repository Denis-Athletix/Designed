"""Paired rendered contrast signals from the browser measurement runner."""

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed" / "scripts" / "measure-web.cjs"


class ContrastChangeTests(unittest.TestCase):
    def run_fixture(self, content, *args):
        with TemporaryDirectory() as directory:
            fixture = Path(directory) / "fixture.html"
            fixture.write_text("<!doctype html>" + content, encoding="utf-8")
            executable = os.environ.get("DESIGNED_CHROMIUM_EXECUTABLE")
            browser_option = ["--executable", executable] if executable else []
            result = subprocess.run(
                ["node", RUNNER, *browser_option, fixture, "--sizes", "400x320", *args],
                cwd=ROOT, capture_output=True, text=True, timeout=90,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn(directory, result.stdout)
            self.assertNotIn("private-contrast", result.stdout)
            self.assertNotIn("matchingKey", result.stdout)
            self.assertNotIn("themeContrastSamples", result.stdout)
            return json.loads(result.stdout)["runs"]

    def test_theme_regressions_compare_both_directions(self):
        [light, dark] = self.run_fixture("""
<style>
  body { color: #111; font: 16px sans-serif; }
  p:nth-child(2) { color: #aaa; }
  @media (prefers-color-scheme: dark) {
    body { background: #111; color: #666; }
    p:nth-child(2) { color: white; }
    p:nth-child(3) { display: none; }
  }
</style>
<main id="private-contrast-main">
  <p>private-contrast-theme-dark</p><p>private-contrast-theme-light</p>
  <p>private-contrast-hidden</p>
</main>
""", "--scheme", "both")
        for run in (light, dark):
            [finding] = run["reviewSignals"]["themeContrastRegression"]
            self.assertEqual(finding["toScheme"], run["scheme"])
            self.assertNotEqual(finding["fromScheme"], run["scheme"])
            self.assertEqual(finding["threshold"], 4.5)
            self.assertGreater(finding["beforeRatio"], 4.5)
            self.assertLess(finding["afterRatio"], 4.5)

    def test_unsupported_backdrops_and_both_failing_themes_are_skipped(self):
        runs = self.run_fixture("""
<style>
  body { background: white; color: #111; font: 16px sans-serif; }
  p:first-child { background: linear-gradient(white, #eee); }
  p:nth-child(2) { color: #aaa; }
  @media (prefers-color-scheme: dark) {
    p { color: #bbb; }
    p:last-child { color: #222; }
  }
</style>
<main><p>private-contrast-gradient</p><p>private-contrast-failing</p><p>private-contrast-still-passing</p></main>
""", "--scheme", "both")
        for run in runs:
            self.assertEqual(run["reviewSignals"]["themeContrastRegression"], [])

    def test_hover_composites_opacity_on_a_sibling_card(self):
        [run] = self.run_fixture("""
<style>
  body { background: #fff; color: #111; font: 16px sans-serif; }
  main { display: flex; gap: 12px; margin: 32px; }
  article { background: #eee; padding: 14px; }
  article:first-child:hover + article { opacity: .25; }
</style>
<main>
  <article><button id="private-contrast-hover">Open card</button></article>
  <article><p>private-contrast-peer</p></article>
</main>
""", "--hover-selector", "#private-contrast-hover")
        [finding] = run["reviewSignals"]["siblingHoverContrastLoss"]
        self.assertEqual(finding["status"], "low-contrast")
        self.assertGreater(finding["beforeRatio"], 4.5)
        self.assertLess(finding["afterRatio"], 4.5)

    def test_hover_direct_body_children_and_excludes_no_threshold_crossing(self):
        [run] = self.run_fixture("""
<style>
  body { background: white; color: #111; font: 16px sans-serif; }
  button { color: #111; background: white; margin: 36px 4px; }
  button:first-of-type:hover ~ button { opacity: .85; }
  button:first-of-type:hover + button { opacity: .25; }
</style>
<button id="private-contrast-hover">Open</button>
<button>private-contrast-peer</button><button>Other action</button>
""", "--hover-selector", "#private-contrast-hover")
        [finding] = run["reviewSignals"]["siblingHoverContrastLoss"]
        self.assertGreater(finding["beforeRatio"], 4.5)
        self.assertLess(finding["afterRatio"], 4.5)


if __name__ == "__main__":
    unittest.main()
