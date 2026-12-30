"""Browser regressions for D25 shadow, palette, icon, tooltip and motion evidence."""

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed" / "scripts" / "measure-web.cjs"


class D25SignalsTests(unittest.TestCase):
    def measure(self, content, *args):
        with TemporaryDirectory() as directory:
            fixture = Path(directory) / "fixture.html"
            fixture.write_text("<!doctype html><title>private-d25-title</title>" + content, encoding="utf-8")
            executable = os.environ.get("DESIGNED_CHROMIUM_EXECUTABLE")
            browser = ["--executable", executable] if executable else []
            result = subprocess.run(
                ["node", RUNNER, *browser, fixture, "--sizes", "400x420", *args],
                cwd=ROOT, capture_output=True, text=True, timeout=90,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn(directory, result.stdout)
            self.assertNotIn("private-d25-", result.stdout)
            return json.loads(result.stdout)["runs"][0]["reviewSignals"]

    def test_repeated_stacked_and_excluded_shadows(self):
        signals = self.measure("""
<style>
  article { display: block; padding: 6px; }
  div > article { box-shadow: 0 2px 5px #0004; }
  aside > article { box-shadow: inset 0 0 8px gray; }
  section > article { box-shadow: 0 1px 3px #0003, 0 3px 6px #0003, 0 5px 8px #0003; }
</style>
<div><article>A</article><article>B</article><article>C</article></div>
<aside><article>A</article><article>B</article><article>C</article></aside>
<section><article>A</article></section>
""")
        stacked, repeated = signals["shadowDensity"]
        self.assertEqual((stacked["kind"], stacked["layerCount"]), ("stacked", 3))
        self.assertEqual((repeated["kind"], repeated["count"], repeated["peerCount"]), ("repeated", 3, 3))

    def test_near_duplicate_peer_borders_report_paints_and_skip_distinct_or_selected(self):
        signals = self.measure("""
<style>
  body { background: #fff; }
  button { color: #111; background: #fff; border: 1px solid #777; }
  button:nth-child(2) { border-color: #797979; }
  button:nth-child(3) { border-color: #257d00; }
  button[aria-pressed=true] { border-color: #787878; }
</style>
<main><button>A</button><button>B</button><button>C</button><button aria-pressed="true">D</button></main>
""")
        result, = signals["nearDuplicateColors"]
        self.assertEqual(result["paint"], "border")
        self.assertEqual(result["colors"], [[119, 119, 119], [121, 121, 121]])
        self.assertEqual(result["sampleCounts"], [1, 1])

    def test_small_and_off_center_inline_svg_ink(self):
        signals = self.measure("""
<style>svg { display: block; width: 24px; height: 24px; }</style>
<button aria-label="private-d25-small">
  <svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="5" fill="none" stroke="black" stroke-width="2"/></svg>
</button>
<button aria-label="private-d25-left">
  <svg viewBox="0 0 24 24"><g transform="translate(1 4)"><rect width="16" height="16"/></g></svg>
</button>
<button aria-label="private-d25-centered">
  <svg viewBox="0 0 24 24"><rect x="2" y="2" width="20" height="20"/></svg>
</button>
<button aria-label="private-d25-complex">
  <svg viewBox="0 0 24 24"><defs><path id="private-d25-reuse" d="M0 0H5V5Z"/></defs>
    <use href="#private-d25-reuse"/></svg>
</button>
<svg viewBox="0 0 24 24"><circle cx="12" cy="12" r="2"/></svg>
""")
        small, shifted = signals["svgIconOccupancy"]
        self.assertTrue(small["small"])
        self.assertFalse(small["offCenter"])
        self.assertEqual(small["inkBounds"], {"x": 6, "y": 6, "width": 12, "height": 12})
        self.assertFalse(shifted["small"])
        self.assertTrue(shifted["offCenter"])
        self.assertEqual(shifted["centerOffset"]["x"], -3)

    def test_tooltip_delay_from_actual_css_hover_and_unknown_without_probe(self):
        fixture = """
<style>
  [role=tooltip] { opacity: 0; }
  button:hover + [role=tooltip] { opacity: 1; transition: opacity 10ms linear 300ms; }
</style>
<button aria-describedby="private-d25-tip">Details</button>
<span role="tooltip" id="private-d25-tip">private-d25-help</span>
<script>throw new Error('private-d25-fixture-script');</script>
"""
        result = self.measure(fixture, "--tooltip-trigger", "button")["tooltipTiming"]
        self.assertEqual(result["status"], "measured")
        self.assertLess(result["hoverOnsetWindowMs"]["from"], result["hoverOnsetWindowMs"]["to"])
        self.assertGreaterEqual(result["hoverOnsetWindowMs"]["to"], 250)
        self.assertLess(result["hoverOnsetWindowMs"]["from"], 500)
        result = self.measure(fixture)["tooltipTiming"]
        self.assertEqual(result, {"status": "unverified", "reason": "tooltip-trigger-not-requested"})

    def test_tooltip_absent_under_hover_is_unverified(self):
        result = self.measure("""
<button aria-describedby="private-d25-tip">Details</button>
<span role="tooltip" id="private-d25-tip" hidden>Help</span>
""", "--tooltip-trigger", "button")["tooltipTiming"]
        self.assertEqual(result["status"], "unverified")
        self.assertEqual(result["reason"], "tooltip-not-observed-during-hover")
        self.assertGreaterEqual(result["observedThroughMs"], 1000)

    def test_tooltip_exposure_checks_opaque_overlays_and_overflow_clipping(self):
        fixture = """
<style>
  .wrap { position: absolute; top: 60px; left: 20px; width: 120px; height: 30px; }
  [role=tooltip] { display: none; position: absolute; inset: 0; width: 120px; height: 30px;
    background: black; color: white; pointer-events: none; }
  [role=tooltip] span { display: block; height: 100%; }
  button:hover + .wrap [role=tooltip] { display: block; }
  .cover { position: absolute; top: 60px; left: 20px; width: 120px; height: 30px;
    background: white; pointer-events: none; }
</style>
<button aria-describedby="private-d25-tip">Details</button>
<div class="wrap"><span role="tooltip" id="private-d25-tip"><span>Help</span></span></div>
"""
        for condition, extra in (
            ("exposed", ""),
            ("covered", '<div class="cover"></div>'),
            ("clipped", "<style>.wrap { height: 0; overflow: hidden; }</style>"),
        ):
            with self.subTest(condition=condition):
                result = self.measure(fixture + extra, "--tooltip-trigger", "button")["tooltipTiming"]
                if condition == "exposed":
                    self.assertEqual(result["status"], "measured")
                    self.assertIn("hoverOnsetWindowMs", result)
                else:
                    self.assertEqual(result["status"], "unverified")
                    self.assertEqual(result["reason"], "tooltip-not-observed-during-hover")
                    self.assertNotIn("hoverOnsetWindowMs", result)

    def test_motion_comparison_detects_scroll_linkage_and_remaining_geometric_motion(self):
        signals = self.measure("""
<style>
  body { min-height: 200vh; }
  @keyframes private-d25-move { from { transform: translateX(0); } to { transform: translateX(100px); } }
  @keyframes private-d25-fade { from { opacity: .7; } to { opacity: 1; } }
  .scroll { animation: private-d25-move linear both; animation-timeline: scroll(root block); }
  .retained { animation: private-d25-move 2s linear infinite; }
  .subtle { animation: private-d25-fade 2s linear infinite; }
  @media (prefers-reduced-motion: reduce) {
    .scroll { animation: none; }
    .subtle { animation: none; }
  }
</style>
<div class="scroll">One</div><p class="retained">Two</p><p class="subtle">Three</p>
""", "--motion-check")
        evidence = signals["scrollDrivenAnimation"]
        self.assertEqual(evidence["status"], "measured")
        scroll, = evidence["samples"]
        self.assertEqual((scroll["type"], scroll["axis"], scroll["movement"]), ("scroll", "block", ["transform"]))
        self.assertEqual(signals["reducedMotion"]["status"], "measured")
        statuses = {sample["before"]["type"]: sample["status"] for sample in signals["reducedMotion"]["samples"]}
        self.assertEqual(statuses, {"scroll": "no-matching-active-motion-observed", "time": "motion-persists"})

    def test_static_fixture_has_scoped_coverage_without_motion_claim(self):
        signals = self.measure("<p>Static</p>", "--motion-check")
        self.assertEqual(signals["scrollDrivenAnimation"]["samples"], [])
        self.assertEqual(signals["reducedMotion"]["reason"], "no-active-geometric-motion-observed")
        self.assertEqual(signals["shadowDensity"], [])
        self.assertEqual(signals["svgIconOccupancy"], [])

    def test_reduced_motion_compares_geometry_when_the_animated_property_changes(self):
        signals = self.measure("""
<style>
  @keyframes private-d25-move { to { transform: translateX(20px); } }
  @keyframes private-d25-translate { to { translate: 20px; } }
  @keyframes private-d25-fade { to { opacity: .7; } }
  div { animation: private-d25-move 2s linear infinite; }
  @media (prefers-reduced-motion: reduce) {
    .switched { animation-name: private-d25-translate; }
    .static { animation: none; }
    .fade { animation-name: private-d25-fade; }
  }
</style>
<div class="switched">One</div><div class="static">Two</div><div class="fade">Three</div>
""", "--motion-check")
        switched, removed, fade = signals["reducedMotion"]["samples"]
        self.assertEqual(switched["status"], "motion-persists")
        self.assertEqual(switched["before"]["movement"], ["transform"])
        remaining, = switched["remaining"]
        self.assertEqual(remaining["movement"], ["translate"])
        for sample in (removed, fade):
            self.assertEqual(sample["status"], "no-matching-active-motion-observed")
            self.assertEqual(sample["remaining"], [])

    def test_interactive_probes_require_local_html(self):
        for args in (("--tooltip-trigger", "button"), ("--motion-check",)):
            with self.subTest(args=args):
                result = subprocess.run(
                    ["node", RUNNER, *args, "https://example.invalid"], cwd=ROOT,
                    capture_output=True, text=True, timeout=10,
                )
                self.assertNotEqual(result.returncode, 0)
                self.assertIn("requires a local HTML fixture", result.stderr)
