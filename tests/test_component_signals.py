"""Browser regressions for the component review signals."""

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed" / "scripts" / "measure-web.cjs"


class ComponentSignalsTests(unittest.TestCase):
    def measure(self, content, *args):
        with TemporaryDirectory() as directory:
            fixture = Path(directory) / "fixture.html"
            fixture.write_text("<!doctype html><title>private-component-title</title>" + content, encoding="utf-8")
            executable = os.environ.get("DESIGNED_CHROMIUM_EXECUTABLE")
            browser_option = ["--executable", executable] if executable else []
            result = subprocess.run(
                ["node", RUNNER, *browser_option, fixture, "--sizes", "400x420", *args],
                cwd=ROOT, capture_output=True, text=True, timeout=90,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn(directory, result.stdout)
            self.assertNotIn("private-component-", result.stdout)
            return json.loads(result.stdout)["runs"][0]["reviewSignals"]

    def test_local_overflow_uses_content_and_component_bounds(self):
        signals = self.measure("""
<style>
  body { margin: 0; font: 16px/20px sans-serif; }
  article { width: 110px; margin: 10px; }
  button, .wide { width: 145px; }
  .clipped { overflow: hidden; }
  .scroller { overflow: auto; }
  .ellipsis { overflow: hidden; text-overflow: ellipsis; white-space: nowrap; }
</style>
<main>
  <article class="clipped"><button>Open record</button></article>
  <article><p>ExtraordinarilyUnbreakableIdentifier</p></article>
  <article class="scroller"><button>Scrollable action</button></article>
  <article class="ellipsis">private-component-intentional-ellipsis</article>
  <article><div class="wide" aria-hidden="true"></div><p>Fits</p></article>
</main>
""")
        clipped, spill = signals["componentOverflow"]
        self.assertTrue(clipped["clipped"])
        self.assertEqual(clipped["axis"], "x")
        self.assertEqual(clipped["samples"][0]["kind"], "control")
        self.assertEqual(clipped["largestExcess"], 35)
        self.assertFalse(spill["clipped"])
        self.assertEqual(spill["samples"][0]["kind"], "text")

    def test_sidebar_fit_spends_space_on_sticky_chrome_and_record_actions(self):
        signals = self.measure("""
<style>
  body { margin: 0; }
  section { width: 160px; height: 100px; overflow: auto; }
  header { position: sticky; top: 0; height: 35px; background: white; }
  ul { margin: 0; padding: 0; list-style: none; }
  li { position: relative; height: 55px; margin-bottom: 30px; }
  li button { position: absolute; top: 50px; height: 24px; }
  .fits { height: 130px; }
</style>
<aside><section><header>Filters</header><ul>
  <li>First record<button>Open</button></li>
  <li>Second record<button>Open</button></li>
</ul></section></aside>
<aside><section class="fits"><header>Filters</header><ul>
  <li>Third record<button>Open</button></li>
  <li>Fourth record<button>Open</button></li>
</ul></section></aside>
<section><p>Prose only</p><p style="height: 150px">More prose</p></section>
""")
        constrained, roomy, prose = signals["scrollRegions"]
        self.assertFalse(constrained["noCompleteItemFits"])
        fit = constrained["sidebarRecordFit"]
        self.assertEqual(fit["usableHeight"], 65)
        self.assertEqual(fit["obscuredHeight"], 35)
        self.assertEqual(fit["recordWithActionsCount"], 2)
        self.assertEqual(fit["typicalRecordAndActionsHeight"], 74)
        self.assertTrue(fit["noCompleteRecordAndActionsFit"])
        self.assertFalse(fit["typicalRecordAndActionsFits"])
        self.assertFalse(roomy["sidebarRecordFit"]["noCompleteRecordAndActionsFit"])
        self.assertTrue(roomy["sidebarRecordFit"]["typicalRecordAndActionsFits"])
        self.assertNotIn("sidebarRecordFit", prose)

    def test_peer_button_dimensions_and_icon_alignment(self):
        signals = self.measure("""
<style>
  section { display: flex; gap: 6px; align-items: center; margin: 10px; }
  button { font: 16px/20px sans-serif; height: 34px; padding: 0 8px; }
  .large { width: 125px; height: 50px; }
  .icon { display: inline-flex; align-items: center; gap: 5px; }
  .icon svg { width: 16px; height: 16px; }
  .offset svg { position: relative; top: 7px; }
</style>
<section>
  <button>Save</button><button>Open</button><button class="large">Copy</button>
</section>
<section>
  <button>Save</button><button>Open selection</button><button>Share this file</button>
</section>
<section>
  <button class="icon"><svg viewBox="0 0 16 16"><circle cx="8" cy="8" r="6"/></svg>Open</button>
  <button class="icon offset"><svg viewBox="0 0 16 16"><circle cx="8" cy="8" r="6"/></svg>More</button>
  <button aria-label="Icon only" class="icon"><svg viewBox="0 0 16 16"><circle cx="8" cy="8" r="6"/></svg></button>
</section>
""")
        outlier, = signals["buttonSizeOutliers"]
        self.assertEqual(outlier["peerCount"], 2)
        self.assertTrue(outlier["heightOutlier"])
        self.assertTrue(outlier["widthOutlier"])
        self.assertEqual(outlier["size"], {"width": 125, "height": 50})
        alignment, = signals["iconTextAlignment"]
        self.assertGreater(alignment["verticalCenterOffset"], 5)

    def test_repeated_content_does_not_emit_text_or_image_sources(self):
        image = "data:image/svg+xml,%3Csvg%20xmlns='http://www.w3.org/2000/svg'%20width='40'%20height='40'%3E%3Ctitle%3Eprivate-component-image%3C/title%3E%3C/svg%3E"
        repeated = "".join(
            f'<article><h2>private-component-sample name</h2><p>Trial metric 42</p>'
            f'<img src="{image}"><button>Choose {index}</button></article>'
            for index in range(4)
        )
        distinct = "".join(
            f'<article><h2>Name {index}</h2><p>Trial metric 42</p><img width="16" height="16" src="{image}"></article>'
            for index in range(4)
        )
        signals = self.measure(f"<main><section>{repeated}</section><section>{distinct}</section></main>")
        self.assertEqual([group["kind"] for group in signals["repeatedContent"]], ["text", "image"])
        for group in signals["repeatedContent"]:
            self.assertEqual(group["count"], 4)
            self.assertEqual(len(group["sampleSelectors"]), 3)

    def test_fixed_bottom_navigation_covers_content_and_last_action(self):
        fixture = """
<style>
  body { margin: 0; }
  main { PADDING }
  section { height: 380px; }
  p { margin: 0; line-height: 30px; }
  nav { position: fixed; bottom: 0; left: 0; right: 0; height: 64px;
        background: white; z-index: LAYER; }
  button { display: block; height: 32px; }
</style>
<main>
  <section aria-hidden="true"></section>
  <p>private-component-visible-under-navigation</p>
  <div style="height: 230px"></div>
  <button>private-component-last-action</button>
</main>
<nav><a href="#home">Home</a><a href="#about">About</a></nav>
"""
        current, = self.measure(fixture.replace("PADDING", "").replace("LAYER", "1"))["fixedBottomNavigation"]
        self.assertEqual(current["coveredCount"], 1)
        self.assertEqual(current["covered"][0]["kind"], "text")
        last, = current["endOfScroll"]
        self.assertEqual(last["kind"], "control")
        self.assertEqual(last["overlapHeight"], 32)

        reserved, = self.measure(
            fixture.replace("PADDING", "padding-bottom: 64px;").replace("LAYER", "1")
        )["fixedBottomNavigation"]
        self.assertEqual(reserved["endOfScroll"], [])
        behind = self.measure(fixture.replace("PADDING", "").replace("LAYER", "-1"))["fixedBottomNavigation"]
        self.assertEqual(behind, [])


if __name__ == "__main__":
    unittest.main()
