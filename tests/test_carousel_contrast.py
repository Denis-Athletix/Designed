"""Browser regressions for contrast on rendered carousel controls."""

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed" / "scripts" / "measure-web.cjs"

PANEL = """
<style>
  section { position: relative; width: 280px; height: 140px; }
  section img { display: block; width: 100%; height: 100%; }
  button { position: absolute; inset: 12px auto auto 16px; width: 48px; height: 40px;
    display: grid; place-items: center; border: 0; padding: 0;
    background: transparent; color: #fff; }
  button + button { inset-inline-start: 72px; }
  svg { width: 18px; height: 18px; }
</style>
<section aria-roledescription="carousel">
  <div aria-roledescription="slide" id="fixture-private-slide">
    <img src="fixture-private-backdrop.svg" alt="fixture-private-image">
  </div>
  <button aria-label="Previous slide" aria-controls="fixture-private-slide">
    <svg aria-hidden="true" viewBox="0 0 18 18">
      <path d="M12 2 L5 9 L12 16" fill="none" stroke="currentColor" stroke-width="3"/>
    </svg>
  </button>
</section>
"""


class CarouselContrastTests(unittest.TestCase):
    def measure(self, body, paint, *args):
        with TemporaryDirectory() as directory:
            fixture = Path(directory) / "fixture.html"
            fixture.write_text("<!doctype html><title>fixture-private-title</title>" + body, encoding="utf-8")
            svg = '<svg xmlns="http://www.w3.org/2000/svg" width="280" height="140">' \
                  f'<path fill="{paint}" d="M0 0 H280 V140 H0 Z"/></svg>'
            fixture.with_name("fixture-private-backdrop.svg").write_text(svg, encoding="utf-8")
            executable = os.environ.get("DESIGNED_CHROMIUM_EXECUTABLE")
            browser = ["--executable", executable] if executable else []
            result = subprocess.run(
                ["node", RUNNER, *browser, fixture, "--sizes", "400x320", *args],
                cwd=ROOT, capture_output=True, text=True, timeout=45,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("fixture-private-", result.stdout)
            self.assertNotIn(directory, result.stdout)
            self.assertNotIn("image/png", result.stdout)
            return json.loads(result.stdout)["runs"][0]["reviewSignals"]["carouselControlContrast"]

    def test_image_pixels_determine_contrast(self):
        finding, = self.measure(PANEL, "#ddd")
        self.assertEqual(finding["status"], "low-contrast")
        self.assertAlmostEqual(finding["ratio"], 1.36, delta=0.04)
        self.assertEqual(finding["threshold"], 3)
        self.assertEqual(self.measure(PANEL, "#252525"), [])

    def test_backing_surface_can_preserve_contrast(self):
        shaded = PANEL + '<style>button { background: rgba(0, 0, 0, .65); }</style>'
        self.assertEqual(self.measure(shaded, "#ddd"), [])

    def test_text_label_has_distinct_threshold(self):
        text = '<button aria-controls="fixture-private-slide">Next</button>'
        body = PANEL[:PANEL.index("  <button")] + text + "</section>"
        finding, = self.measure(body, "#888")
        self.assertEqual(finding["status"], "low-contrast")
        self.assertEqual(finding["threshold"], 4.5)
        self.assertGreater(finding["ratio"], 3)

    def test_scope_and_limit(self):
        self.assertEqual(self.measure(PANEL, "#ddd", "--selector", "img"), [])
        self.assertEqual(self.measure(PANEL, "#ddd", "--limit", "2"), [])
        finding, = self.measure(PANEL, "#ddd", "--selector", "button")
        self.assertEqual(finding["status"], "low-contrast")

    def test_occluded_control_is_unverified(self):
        covered = PANEL + '<style>div { position: relative; z-index: 1 }</style>'
        observation, = self.measure(covered, "#ddd")
        self.assertEqual(observation["status"], "unverified")
        self.assertEqual(observation["reason"], "clip-or-occlusion")


if __name__ == "__main__":
    unittest.main()
