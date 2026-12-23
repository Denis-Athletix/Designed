"""Browser regressions for carousel synchronization and action-neighbor shifts."""

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed" / "scripts" / "measure-web.cjs"


class ReelMotionTests(unittest.TestCase):
    def measure(self, first, second=None):
        with TemporaryDirectory(prefix="private-reel-motion-") as directory:
            first_path = Path(directory) / "first.html"
            first_path.write_text("<!doctype html>" + first, encoding="utf-8")
            executable = os.environ.get("DESIGNED_CHROMIUM_EXECUTABLE")
            command = ["node", RUNNER, "--sizes", "400x420"]
            if executable:
                command += ["--executable", executable]
            if second is not None:
                second_path = Path(directory) / "second.html"
                second_path.write_text("<!doctype html>" + second, encoding="utf-8")
                command += ["--primary-selector", "#private-action", "--compare-with", second_path]
            result = subprocess.run(
                command + [first_path], cwd=ROOT, capture_output=True, text=True, timeout=90,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("private-", result.stdout)
            return json.loads(result.stdout)["runs"][0]["reviewSignals"]

    @staticmethod
    def carousel(offset, current, *, linked=True):
        return f"""
<style>
  .viewport {{ width: 200px; height: 80px; overflow: hidden }}
  .track {{ display: flex; transform: translateX({offset}px) }}
  .track > div {{ flex: 0 0 200px; height: 80px }}
</style>
<section aria-roledescription="carousel" aria-label="private-carousel">
  <div class="viewport"><div class="track">
    <div id="private-first" aria-roledescription="slide">private-slide-one</div>
    <div id="private-second" aria-roledescription="slide">private-slide-two</div>
  </div></div>
  <button aria-controls="private-first" aria-current="{str(current == 1).lower()}">1</button>
  <button aria-controls="{'private-second' if linked else 'private-first'}"
    aria-current="{str(current == 2).lower()}">2</button>
</section>"""

    def test_carousel_detects_indicator_mismatch_by_clipped_slide_visibility(self):
        signals = self.measure(self.carousel(-188, 1))
        [finding] = signals["carouselIndicatorMismatch"]
        self.assertEqual(finding["status"], "mismatch")
        self.assertNotEqual(finding["indicatedSlideSelector"], finding["visibleSlideSelector"])
        self.assertEqual(finding["visibleFraction"], 0.94)
        self.assertEqual(finding["runnerUpFraction"], 0.06)

    def test_carousel_accepts_matching_selection_with_next_slide_preview(self):
        signals = self.measure(self.carousel(-188, 2))
        self.assertEqual(signals["carouselIndicatorMismatch"], [])

    def test_carousel_keeps_mid_swipe_and_ambiguous_links_unverified(self):
        scenarios = (
            (self.carousel(-100, 1), "dominant-slide-unresolved"),
            (self.carousel(-200, 1, linked=False), "carousel-indicators-ambiguous"),
        )
        for source, expected in scenarios:
            with self.subTest(reason=expected):
                [sample] = self.measure(source)["carouselIndicatorMismatch"]
                self.assertEqual((sample["status"], sample["reason"]), ("unverified", expected))

    def test_carousel_does_not_confirm_a_slide_under_an_overlay(self):
        source = self.carousel(-200, 1) + """
<div style="position:fixed;inset:8px auto auto 8px;width:200px;height:80px;background:#fff"></div>"""
        [sample] = self.measure(source)["carouselIndicatorMismatch"]
        self.assertEqual((sample["status"], sample["reason"]), ("unverified", "dominant-slide-obscured"))

    @staticmethod
    def actions(width, *, pending=False, extra=False):
        return f"""
<style>
  .actions {{ display: flex; gap: 8px }}
  #private-action {{ width: {width}px }}
</style>
<div class="actions">
  <button id="private-action" {'disabled' if pending else ''}>{'private-saving' if pending else 'private-save'}</button>
  <button>private-cancel</button>
  {"<button>private-extra</button>" if extra else ""}
</div>"""

    def test_button_neighbor_shift_measures_displacement_across_action_states(self):
        signals = self.measure(self.actions(90), self.actions(50, pending=True))
        finding = signals["buttonNeighborShift"]
        self.assertEqual((finding["status"], finding["compared"]), ("shifted", 1))
        [shift] = finding["shifts"]
        self.assertEqual(shift["delta"], {"x": -40, "y": 0, "distance": 40})
        self.assertTrue(shift["selector"].startswith(":root > :nth-child("))

    def test_button_neighbor_shift_does_not_flag_fixed_slot(self):
        signals = self.measure(self.actions(90), self.actions(90, pending=True))
        self.assertEqual(signals["buttonNeighborShift"]["status"], "stable")
        self.assertEqual(signals["buttonNeighborShift"]["shifts"], [])

    def test_button_neighbor_shift_does_not_pair_different_action_groups(self):
        signals = self.measure(self.actions(90), self.actions(50, pending=True, extra=True))
        self.assertEqual(signals["buttonNeighborShift"], {
            "status": "unverified", "reason": "neighbor-structure-mismatch",
        })
