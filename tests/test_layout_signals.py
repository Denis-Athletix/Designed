"""Browser regressions for responsive layout review signals."""

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed" / "scripts" / "measure-web.cjs"


class LayoutSignalsTests(unittest.TestCase):
    def measure(self, content, *args, sizes="400x420"):
        with TemporaryDirectory() as directory:
            fixture = Path(directory) / "fixture.html"
            fixture.write_text("<!doctype html><title>private-layout-title</title>" + content, encoding="utf-8")
            executable = os.environ.get("DESIGNED_CHROMIUM_EXECUTABLE")
            browser_option = ["--executable", executable] if executable else []
            result = subprocess.run(
                ["node", RUNNER, *browser_option, fixture, "--sizes", sizes, *args],
                cwd=ROOT, capture_output=True, text=True, timeout=90,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn(directory, result.stdout)
            self.assertNotIn("private-layout-", result.stdout)
            return [run["reviewSignals"] for run in json.loads(result.stdout)["runs"]]

    def test_truncation_requires_real_clipping_and_no_evident_recovery(self):
        long_text = "private-layout-long-account-name"
        clamp_text = "A long line of words that needs several rendered lines within this small container."
        signals, = self.measure(f"""
<style>
  body {{ margin: 10px; font: 16px/20px sans-serif; }}
  p {{ margin: 6px 0; width: 100px; }}
  .private-layout-ellipsis {{ overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }}
  .clamp {{ display: -webkit-box; -webkit-box-orient: vertical; -webkit-line-clamp: 2; overflow: hidden; }}
  .no-clamp {{ display: block; }}
  .offscreen {{ position: absolute; top: 500px; }}
</style>
<p class="private-layout-ellipsis"><span>{long_text}</span></p>
<p class="private-layout-ellipsis" title="{long_text}">{long_text}</p>
<p class="private-layout-ellipsis" title="Different value">{long_text}</p>
<p class="private-layout-ellipsis" aria-describedby="private-layout-tip" tabindex="0">{long_text}</p>
<span role="tooltip" id="private-layout-tip" hidden>{long_text}</span>
<p class="private-layout-ellipsis">Fits</p>
<p class="clamp">{clamp_text}</p>
<p class="clamp">Also fits</p>
<p class="clamp no-clamp">{clamp_text}</p>
<p class="private-layout-ellipsis offscreen">{long_text}</p>
""")
        ellipsis, incomplete_title, clamped = signals["truncatedText"]
        self.assertEqual([ellipsis["kind"], incomplete_title["kind"], clamped["kind"]],
                         ["ellipsis", "ellipsis", "line-clamp"])
        self.assertEqual(ellipsis["excess"], incomplete_title["excess"])
        self.assertGreater(ellipsis["excess"], 2)
        self.assertEqual(clamped["lineLimit"], 2)
        self.assertGreater(clamped["excess"], 2)

    def test_fixed_header_requires_overlap_and_a_painted_layer_in_front(self):
        fixture = """
<style>
  body { margin: 0; }
  header { position: fixed; top: 0; width: 100%; height: 45px;
           background: PAINT; z-index: STACK; }
  main { height: 600px; padding-top: PAD; }
  p { margin: 0; line-height: 24px; }
</style>
<header>Navigation</header>
<main><p>private-layout-first-record</p></main>
"""
        found, = self.measure(fixture.replace("PAD", "0").replace("STACK", "1").replace("PAINT", "white"))
        cleared, = self.measure(fixture.replace("PAD", "45px").replace("STACK", "1").replace("PAINT", "white"))
        behind, = self.measure(fixture.replace("PAD", "0").replace("STACK", "1").replace("PAINT", "transparent"))
        header, = found["topHeaderObstruction"]
        self.assertEqual(header["layerPosition"], "fixed")
        self.assertIsNone(header["scrollRegionSelector"])
        self.assertEqual(header["coveredCount"], 1)
        self.assertEqual(header["covered"][0]["kind"], "text")
        self.assertEqual(cleared["topHeaderObstruction"], [])
        self.assertEqual(behind["topHeaderObstruction"], [])

    def test_scrolled_sticky_header_reports_current_focus(self):
        fixture = """
<style>
  body { margin: 0; }
  section { width: 240px; height: 140px; overflow: auto; }
  header { position: sticky; top: 0; height: 40px; background: white; z-index: 1; }
  button { display: block; margin-top: 33px; height: 24px; }
</style>
<section>
  <header>Filters</header>
  <button>private-layout-record-action</button>
  <div style="height: 250px"></div>
</section>
<script>
  const panel = document.querySelector("section");
  panel.scrollTop = 65;
  FOCUS
</script>
"""
        found, = self.measure(fixture.replace("FOCUS", 'document.querySelector("button").focus({ preventScroll: true });'))
        passing, = self.measure(fixture.replace("FOCUS", ""))
        header, = found["topHeaderObstruction"]
        self.assertEqual(header["layerPosition"], "sticky")
        self.assertIsNotNone(header["scrollRegionSelector"])
        self.assertEqual(header["focusedCount"], 1)
        covered, = header["covered"]
        self.assertTrue(covered["focused"])
        self.assertEqual(covered["kind"], "control")
        self.assertEqual(covered["overlapHeight"], 24)
        self.assertEqual(passing["topHeaderObstruction"], [])

    def test_map_overlap_uses_visible_marker_rectangles_only_on_a_map(self):
        signals, = self.measure("""
<style>
  section { position: relative; width: 300px; height: 120px; overflow: hidden; }
  button { padding: 0; width: 24px; height: 24px; position: absolute; top: 20px; }
</style>
<section class="leaflet-container private-layout-map">
  <button class="leaflet-marker-icon" aria-label="private-layout-first" style="left: 20px"></button>
  <button class="leaflet-marker-icon" aria-label="private-layout-second" style="left: 31px"></button>
  <button class="leaflet-marker-icon" style="left: 54px"></button>
  <button class="leaflet-marker-icon marker-cluster" style="left: 22px"></button>
  <button class="leaflet-marker-icon" style="left: 299px"></button>
  <button class="leaflet-marker-icon" style="left: 298px"></button>
</section>
<section>
  <button data-map-marker style="left: 20px"></button>
  <button data-map-marker style="left: 20px"></button>
</section>
""")
        pair, = signals["mapMarkerOverlap"]
        self.assertEqual(len(pair["markerSelectors"]), 2)
        self.assertEqual(pair["overlapWidth"], 13)
        self.assertEqual(pair["overlapHeight"], 24)
        self.assertEqual(pair["overlapFraction"], 0.54)

    def test_card_dimension_comparison_skips_spans_and_short_final_rows(self):
        wide, narrow = self.measure("""
<style>
  body { margin: 0; }
  section { display: grid; grid-template-columns: repeat(3, 1fr); gap: 4px; }
  article { box-sizing: border-box; height: 40px; border: 1px solid; }
  .small { width: 70%; height: 25px; }
  .span { grid-column: span 2; }
  @media (max-width: 350px) { section { grid-template-columns: 1fr; } .span { grid-column: auto; } }
</style>
<section>
  <article>Regular</article><article class="small">Smaller</article><article>Regular</article>
  <article class="span">Featured</article><article>Regular</article>
  <article class="small">Short final row</article>
</section>
<section style="grid-template-columns: 2fr 1fr 1fr">
  <article>Wide track</article><article>Regular</article><article>Regular</article>
</section>
""", sizes="400x420,320x420")
        card, = wide["cardDimensionOutliers"]
        self.assertEqual(card["columnCount"], 3)
        self.assertEqual(card["size"]["height"], 25)
        self.assertEqual(card["peerHeight"], 40)
        self.assertLess(card["size"]["width"], card["peerWidth"])
        self.assertEqual(narrow["cardDimensionOutliers"], [])


if __name__ == "__main__":
    unittest.main()
