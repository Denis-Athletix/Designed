"""Integration tests for the screenshot and web measurement commands."""

import json
import os
from pathlib import Path
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest

from PIL import Image


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "designed" / "scripts"


class MeasurementTests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.fixture = Path(directory.name)

    def run_command(self, *args):
        return subprocess.run(args, cwd=ROOT, capture_output=True, text=True, timeout=90)

    def read_json(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn(str(self.fixture), result.stdout)
        return json.loads(result.stdout)

    def assert_error(self, result, message):
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn(message, result.stderr)
        self.assertNotIn(str(self.fixture), result.stderr)

    def run_image(self, image, *args):
        return self.run_command(sys.executable, SCRIPTS / "measure-image.py", image, *args)

    def run_web(self, fixture, *args):
        executable = os.environ.get("DESIGNED_CHROMIUM_EXECUTABLE")
        browser_option = ["--executable", executable] if executable else []
        return self.run_command("node", SCRIPTS / "measure-web.cjs", *browser_option, fixture, *args)

    def test_image(self):
        path = self.fixture / "capture.png"
        with Image.new("RGBA", (8, 4), "black") as image:
            image.paste("white", (2, 0, 7, 3))
            image.putpixel((7, 0), (90, 120, 140, 40))
            image.save(path)
        original = path.read_bytes()
        data = self.read_json(self.run_image(
            path, "--scale", "2", "--contrast", "0,0,2,0", "--contrast", "0,0,7,0",
            "--box", "0,0,2,3", "--box", "3,1,4,2", "--box", "6,3,2,1",
            "--row", "0", "--column", "3",
        ))
        self.assertEqual(data["image"]["color_space"], "assumed_srgb")
        self.assertEqual(data["contrast"][0]["ratio"], 21)
        alpha_pair = data["contrast"][1]
        self.assertIsNone(alpha_pair["ratio"])
        self.assertEqual(alpha_pair["reason"], "nonopaque_sample")
        self.assertEqual(alpha_pair["samples"][1]["rgba_srgb"], [90, 120, 140, 40])
        self.assertEqual(data["boxes"][1]["layout_units"], {"x": 1.5, "y": .5, "width": 2, "height": 1})
        first_pair, second_pair = data["box_pairs"]
        self.assertEqual(first_pair["signed_gap"]["image_px"], {"x": 1, "y": -2})
        self.assertEqual(first_pair["edge_delta"]["layout_units"], {"left": 1.5, "top": .5, "right": 2.5, "bottom": 0})
        self.assertEqual(second_pair["signed_gap"]["image_px"], {"x": -1, "y": 0})
        row, column = data["scans"]
        self.assertEqual([run["image_px"]["length"] for run in row["runs"]], [2, 5, 1])
        self.assertEqual(row["runs"][-1]["image_px"]["end_exclusive"], 8)
        self.assertEqual([run["layout_units"]["length"] for run in column["runs"]], [1.5, .5])
        self.assertEqual(path.read_bytes(), original)
        self.assert_error(self.run_image(path, "--box", "8,0,1,1"), "outside the image")
        self.assert_error(self.run_image(path, "--scale", "nan"), "finite positive number")

    def test_web(self):
        path = self.fixture / "fixture.html"
        path.write_text("""<!doctype html>
<title>fixture-private-title</title>
<link rel="stylesheet" href="fixture.css">
<main id="fixture-private-scope">
  <section><button>AB</button><button>CD</button><button disabled>EF</button></section>
  <div class="fixture-private-solid">fixture-private-visible-text</div>
  <div class="gradient">Gradient</div>
  <div class="low">Low contrast</div>
  <div class="wrap">aaaa bbbb cccc dddd eeee</div>
  <div class="clip">aaaa bbbb cccc dddd eeee</div>
  <input type="hidden" value="fixture-private-input">
</main>
<aside><button>fixture-private-out-of-scope</button></aside>
""", encoding="utf-8")
        (self.fixture / "fixture.css").write_text("""
body { margin: 0; font: 16px/20px monospace; color: #000; background: #fff; }
main { min-width: 440px; }
section { display: flex; column-gap: 7px; }
button { flex: none; box-sizing: border-box; width: 20px; height: 20px;
         font: 12px monospace; padding: 0; border: 0; }
.fixture-private-solid { background: #fff; color: #000; }
.gradient { background: linear-gradient(#fff,#ccc); }
.low { background: #fff; color: #bbb; }
.wrap, .clip { width: 72px; }
.clip { overflow: hidden; white-space: nowrap; text-overflow: ellipsis; }
@media (prefers-color-scheme: dark) {
  .fixture-private-solid { background: #000; color: #aaa; }
}
""", encoding="utf-8")

        result = self.run_web(
            path, "--sizes", "320x640,800x640", "--scheme", "both",
            "--selector", "main", "--wait-for", "section button",
        )
        data = self.read_json(result)
        self.assertNotIn("fixture-private-", result.stdout)
        runs = {(run["requestedWidth"], run["scheme"]): run for run in data["runs"]}
        self.assertEqual(set(runs), {(320, "light"), (320, "dark"), (800, "light"), (800, "dark")})
        light = runs[320, "light"]
        self.assertNotIn("stateExploration", light)
        self.assertEqual(light["pageOverflowX"], 120)
        self.assertEqual(runs[800, "light"]["pageOverflowX"], 0)
        self.assertEqual(light["viewport"]["width"], 320)
        self.assertIsNone(light["httpStatus"])
        measurements = light["measurements"]
        self.assertTrue(any(item["layout"]["gap"]["column"] == "7px" for item in measurements))
        controls = [item for item in measurements if item["kind"] == "control"]
        self.assertEqual(len(controls), 3)
        self.assertEqual(controls[0]["control"]["nearest"], {
            "selector": controls[1]["selector"], "gap": 7, "overlap": False,
        })
        self.assertIn("small-target", controls[0]["flags"])
        self.assertTrue(controls[2]["control"]["disabled"])
        self.assertNotIn("small-target", controls[2]["flags"])
        text = [item for item in measurements if item["kind"] == "text"]
        solid = next(item for item in text if item["text"]["contrast"]["ratio"] == 21)
        dark = next(item for item in runs[320, "dark"]["measurements"] if item["selector"] == solid["selector"])
        self.assertAlmostEqual(dark["text"]["contrast"]["ratio"], 9.03956, places=4)
        self.assertTrue(any(item["text"]["contrast"] == {"ratio": None, "reason": "layered-background"}
                            for item in text))
        self.assertTrue(any("low-text-contrast" in item["flags"] for item in text))
        self.assertTrue(any(item["text"]["lines"] > 1 for item in text))
        self.assertTrue(any({"overflow-x", "clipping-x", "possible-ellipsis"} <= set(item["flags"])
                            for item in text))

        limited = self.read_json(self.run_web(path, "--sizes", "320x640", "--selector", "section", "--limit", "1"))
        self.assertEqual(limited["runs"][0]["inspected"], 1)
        self.assertTrue(limited["runs"][0]["truncated"])
        self.assert_error(
            self.run_web(path, "--sizes", "320x640", "--selector", "[fixture-private-unmatched]"),
            "scope selector",
        )

    def test_web_review_signals(self):
        path = self.fixture / "review-signals.html"
        path.write_text("""<!doctype html>
<title>review-private-title</title>
<style>
  section { width: 180px; border-radius: 20px; padding: 8px; background: #ddd; }
  article { height: 48px; border-radius: 12px; background: #fff; }
  .review-private-radius { border-radius: 20px; }
  h2 { width: 18ch; font: 20px/24px monospace; }
  .wide { width: 30ch; }
</style>
<main>
  <section><article class="review-private-radius">review-private-content</article></section>
  <section><article>Matched corners</article></section>
  <h2>abcdefgh abcdefg Abcd</h2>
  <h2 class="wide">abcdefgh abcdefg Abcd</h2>
  <h2>abcdefgh abcdefg abcdefghi</h2>
</main>
""", encoding="utf-8")
        result = self.run_web(path, "--sizes", "400x640", "--selector", "main")
        signals = self.read_json(result)["runs"][0]["reviewSignals"]
        self.assertNotIn("review-private-", result.stdout)
        self.assertNotIn("Abcd", result.stdout)

        self.assertEqual(len(signals["nestedRadii"]), 1)
        radius = signals["nestedRadii"][0]
        self.assertTrue(radius["outerSelector"].endswith(" > :nth-child(1)"))
        self.assertEqual(radius["innerSelector"], radius["outerSelector"] + " > :nth-child(1)")
        self.assertEqual(radius["inset"], {"top": 8, "right": 8, "bottom": 8, "left": 8})
        self.assertEqual(len({corner["corner"] for corner in radius["corners"]}), 4)
        for corner in radius["corners"]:
            self.assertEqual(corner["outerRadius"], 20)
            self.assertEqual(corner["innerRadius"], 20)
            self.assertEqual(corner["expectedRadius"], 12)
            self.assertEqual(corner["delta"], 8)

        self.assertEqual(len(signals["headingWrap"]), 1)
        heading = signals["headingWrap"][0]
        self.assertTrue(heading["selector"].endswith(" > :nth-child(3)"))
        self.assertEqual(heading["lineCount"], 2)
        self.assertEqual(heading["lastLineWordCount"], 1)
        self.assertEqual(heading["lastWordLength"], 4)

    def test_web_scroll_regions(self):
        path = self.fixture / "scroll-regions.html"
        records = "".join(f"<li>scroll-private-record-{index}</li>" for index in range(6))
        path.write_text(f"""<!doctype html>
<title>scroll-private-title</title>
<style>
  body {{ margin: 0; }}
  ul {{ margin: 0; padding: 0; list-style: none; }}
  .scroll-private-collection {{ overflow-y: auto; height: 108px; }}
  li {{ height: 132px; }}
  @media (min-width: 500px) {{ .scroll-private-collection {{ height: 200px; }} }}
  @media (min-width: 700px) {{ .scroll-private-collection {{ height: 792px; }} }}
  .scroll-private-outer {{ height: 180px; overflow-y: auto; }}
  .scroll-private-inner {{ height: 96px; overflow-y: auto; }}
  .scroll-private-spacer {{ height: 250px; }}
  .scroll-private-prose {{ height: 88px; overflow-y: auto; }}
  p {{ margin: 0; height: 50px; }}
  .scroll-private-clipped {{ height: 80px; overflow: hidden; }}
  [role="listbox"], .scroll-private-with-heading {{ height: 100px; overflow-y: auto; }}
  [role="option"] {{ height: 120px; }}
  h2 {{ margin: 0; height: 32px; }}
</style>
<main id="scroll-private-scope">
  <ul class="scroll-private-collection">{records}</ul>
  <section class="scroll-private-outer">
    <div class="scroll-private-inner"><div class="scroll-private-spacer">Inner detail</div></div>
    <div class="scroll-private-spacer">Outer detail</div>
  </section>
  <article class="scroll-private-prose">
    <p>First paragraph of prose.</p>
    <p>Second paragraph of prose.</p>
    <p>Third paragraph of prose.</p>
  </article>
  <section class="scroll-private-clipped"><div class="scroll-private-spacer">Clipped detail</div></section>
  <div role="listbox" tabindex="0" aria-label="scroll-private-choices">
    <div role="option" aria-selected="true">scroll-private-first-option</div>
    <div role="option" aria-selected="false">Second option</div>
    <div role="option" aria-selected="false">Third option</div>
  </div>
  <section class="scroll-private-with-heading">
    <h2>scroll-private-static-heading</h2>
    <ul>{records}</ul>
  </section>
</main>
""", encoding="utf-8")

        result = self.run_web(path, "--sizes", "400x1400,600x1400,800x1400",
                              "--selector", "#scroll-private-scope")
        runs = self.read_json(result)["runs"]
        self.assertNotIn("scroll-private-", result.stdout)
        regions = {
            run["requestedWidth"]: {
                region["selector"]: region for region in run["reviewSignals"]["scrollRegions"]
            } for run in runs
        }
        main = ":root > :nth-child(2) > :nth-child(1)"
        collection = main + " > :nth-child(1)"
        outer = main + " > :nth-child(2)"
        inner = outer + " > :nth-child(1)"
        prose = main + " > :nth-child(3)"
        listbox = main + " > :nth-child(5)"
        headed = main + " > :nth-child(6)"
        self.assertEqual(set(regions[400]), {collection, outer, inner, prose, listbox, headed})

        small = regions[400][collection]
        self.assertEqual(small["clientHeight"], 108)
        self.assertEqual(small["contentHeight"], 792)
        self.assertEqual(small["recordCount"], 6)
        for field in ("firstRecordHeight", "typicalRecordHeight", "largestRecordHeight"):
            self.assertEqual(small[field], 132)
        self.assertIs(small["noCompleteItemFits"], True)
        self.assertIsNone(small["scrollableAncestorSelector"])

        expanded = regions[600][collection]
        self.assertEqual(expanded["clientHeight"], 200)
        self.assertEqual(expanded["contentHeight"], 792)
        self.assertIs(expanded["noCompleteItemFits"], False)
        self.assertNotIn(collection, regions[800])

        self.assertIsNone(regions[400][outer]["scrollableAncestorSelector"])
        self.assertEqual(regions[400][inner]["scrollableAncestorSelector"], outer)
        self.assertIsNone(regions[400][prose]["scrollableAncestorSelector"])
        self.assertEqual(regions[400][prose]["contentHeight"], 150)
        self.assertEqual(regions[400][prose]["recordCount"], 0)
        for field in ("firstRecordHeight", "typicalRecordHeight", "largestRecordHeight", "noCompleteItemFits"):
            self.assertIsNone(regions[400][prose][field])

        for selector, count, record_height, content_height in (
            (listbox, 3, 120, 360),
            (headed, 6, 132, 824),
        ):
            with self.subTest(selector=selector):
                region = regions[400][selector]
                self.assertEqual(region["recordCount"], count)
                self.assertEqual(region["contentHeight"], content_height)
                self.assertEqual(region["typicalRecordHeight"], record_height)
                self.assertIs(region["noCompleteItemFits"], True)

        limited = self.read_json(self.run_web(
            path, "--sizes", "400x1400", "--selector", ".scroll-private-collection", "--limit", "3",
        ))["runs"][0]
        self.assertTrue(limited["truncated"])
        incomplete = limited["reviewSignals"]["scrollRegions"]
        self.assertEqual(len(incomplete), 1)
        self.assertEqual(incomplete[0]["selector"], collection)
        self.assertEqual(incomplete[0]["recordCount"], 0)
        self.assertIsNone(incomplete[0]["noCompleteItemFits"])

    def test_web_state_exploration(self):
        path = self.fixture / "state-private-fixture.html"
        path.write_text("""<!doctype html>
<title>state-private-title</title>
<style>
  body { margin: 0; }
  ul { margin: 0; padding: 0; list-style: none; height: 90px; overflow-y: auto; }
  li { height: 120px; }
</style>
<main id="state-private-scope">
  <details><summary>state-private-summary</summary>
    <ul><li>state-private-record</li><li>Second</li><li>Third</li></ul>
  </details>
  <form>
    <input required aria-label="state-private-text-label">
    <input required type="email" aria-label="state-private-email-label">
    <input required value="state-private-prefilled" aria-label="Already populated">
    <input required disabled aria-label="Disabled">
    <button type="submit">state-private-submit</button>
    <select aria-label="Unsupported"><option>state-private-option</option></select>
  </form>
  <details name="state-private-group" open><summary>First grouped item</summary></details>
  <details name="state-private-group"><summary>Second grouped item</summary></details>
</main>
<aside><details><summary>Outside scope</summary><p>Outside content</p></details></aside>
<script>
  document.querySelector('main').style.minWidth = '1200px'
  document.querySelector('input').value = 'state-private-script-ran'
</script>
""", encoding="utf-8")
        original = path.read_bytes()
        result = self.run_web(path, "--explore-states", "--sizes", "400x640",
                              "--selector", "#state-private-scope")
        run, = self.read_json(result)["runs"]
        self.assertNotIn("state-private-", result.stdout)
        self.assertEqual(path.read_bytes(), original)
        self.assertEqual(run["pageOverflowX"], 0)
        self.assertEqual(run["reviewSignals"]["scrollRegions"], [])
        exploration = run["stateExploration"]
        self.assertFalse(exploration["truncated"])
        self.assertTrue(exploration["limitations"])
        self.assertEqual(exploration["skipped"], {"prefilled": 1, "disabled": 1, "named-details": 2})

        details, text, email = exploration["traces"]
        self.assertEqual([trace["kind"] for trace in (details, text, email)],
                         ["details", "text", "email"])
        scope = ":root > :nth-child(2) > :nth-child(1)"
        self.assertEqual(details["selector"], scope + " > :nth-child(1)")
        self.assertEqual(text["selector"], scope + " > :nth-child(2) > :nth-child(1)")
        self.assertEqual(email["selector"], scope + " > :nth-child(2) > :nth-child(2)")

        self.assertEqual([step["state"] for step in details["steps"]],
                         ["initial", "expanded", "collapsed", "restored"])
        self.assertEqual([step["open"] for step in details["steps"]],
                         [False, True, False, False])
        list_region, = details["steps"][1]["scrollRegions"]
        self.assertEqual(list_region["selector"], details["selector"] + " > :nth-child(2)")
        self.assertEqual(list_region["clientHeight"], 90)
        self.assertEqual(list_region["contentHeight"], 360)
        self.assertEqual(list_region["recordCount"], 3)
        self.assertIs(list_region["noCompleteItemFits"], True)

        for trace, intermediate in ((text, "partial"), (email, "invalid")):
            with self.subTest(kind=trace["kind"]):
                steps = {step["state"]: step for step in trace["steps"]}
                self.assertEqual(list(steps), ["initial", "focused", intermediate,
                                               "corrected", "cleared", "restored"])
                self.assertIs(steps["initial"]["focused"], False)
                self.assertIs(steps["focused"]["focused"], True)
                self.assertIs(steps[intermediate]["empty"], False)
                self.assertIs(steps["corrected"]["empty"], False)
                self.assertIs(steps["corrected"]["validity"]["valid"], True)
                for state in ("initial", "focused", "cleared", "restored"):
                    self.assertIs(steps[state]["empty"], True)
                    self.assertIs(steps[state]["validity"]["valueMissing"], True)
                self.assertIs(steps["restored"]["focused"], False)
        self.assertIs(email["steps"][2]["validity"]["typeMismatch"], True)
        self.assertIs(email["steps"][3]["validity"]["typeMismatch"], False)

        limited, = self.read_json(self.run_web(
            path, "--explore-states", "--sizes", "400x640",
            "--selector", "#state-private-scope", "--limit", "1",
        ))["runs"]
        self.assertEqual(limited["stateExploration"]["inspected"], 1)
        self.assertEqual(limited["stateExploration"]["traces"], [])
        self.assertIs(limited["stateExploration"]["truncated"], True)

    def test_web_state_exploration_refuses_remote_inputs(self):
        result = self.run_web("https://state-private-url.invalid", "--explore-states")
        self.assert_error(result, "--explore-states requires a local HTML fixture.")
        self.assertNotIn("state-private-url", result.stderr)

    def test_web_separation_signals(self):
        path = self.fixture / "separation-signals.html"
        path.write_text("""<!doctype html>
<title>separation-private-title</title>
<style>
  main { background: white; color: #111; }
  section { margin: 12px; }
  .separation-private-rows > div { border-bottom: 1px solid #aaa; }
  hr { margin: 8px 0; border: 0; border-top: 1px solid #aaa; }
  .separation-private-transparent > hr { border-top-color: transparent; }
  .separation-private-hidden > hr { visibility: hidden; }
  .separation-private-frame > div { margin: 4px; padding: 4px; border: 1px solid #777; }
  .separation-private-control > button { border: 1px solid #777; }
  .separation-private-layered > div {
    margin: 4px; padding: 4px; border: 1px solid #777;
    background: #ddd; box-shadow: 0 2px 4px rgb(0 0 0 / 30%);
  }
</style>
<main id="separation-private-scope">
  <section class="separation-private-rows">
    <div>separation-private-first</div><div>Second</div><div>Third</div>
  </section>
  <section><hr><hr><hr></section>
  <section class="separation-private-transparent"><hr><hr><hr></section>
  <section class="separation-private-hidden"><hr><hr><hr></section>
  <section class="separation-private-frame"><div>First</div><div>Second</div><div>Third</div></section>
  <section class="separation-private-control"><button>One</button><button>Two</button><button>Three</button></section>
  <section class="separation-private-layered"><div>Layered surface</div></section>
</main>
""", encoding="utf-8")

        result = self.run_web(path, "--sizes", "400x640", "--selector", "#separation-private-scope")
        signals = self.read_json(result)["runs"][0]["reviewSignals"]
        self.assertNotIn("separation-private-", result.stdout)

        main = ":root > :nth-child(2) > :nth-child(1)"
        rows = main + " > :nth-child(1)"
        rules = main + " > :nth-child(2)"
        frames = main + " > :nth-child(5)"
        layered = main + " > :nth-child(7) > :nth-child(1)"
        dividers = {item["selector"]: item for item in signals["repeatedDividers"]}
        self.assertEqual(set(dividers), {rows, rules})
        for item in dividers.values():
            self.assertEqual(item["count"], 3)
            self.assertEqual(item["sampleSelectors"], [
                item["selector"] + f" > :nth-child({index})" for index in range(1, 4)
            ])
        self.assertEqual(len(signals["repeatedFrames"]), 1)
        frame_group = signals["repeatedFrames"][0]
        self.assertEqual(frame_group["selector"], frames)
        self.assertEqual(frame_group["count"], 3)
        self.assertEqual(len(frame_group["sampleSelectors"]), 3)

        self.assertEqual(len(signals["redundantSeparation"]), 1)
        separation = signals["redundantSeparation"][0]
        self.assertEqual(separation["selector"], layered)
        self.assertEqual(separation["borderSideCount"], 4)
        self.assertGreater(separation["fillDelta"], 0)
        self.assertEqual(separation["shadowCount"], 1)

    def test_web_accent_edge_signals(self):
        path = self.fixture / "accent-edges.html"
        path.write_text("""<!doctype html>
<style>
  main { --accent: #6150d3; background: white; color: #111; }
  main > * { position: relative; display: block; width: 200px; min-height: 32px; }
  .private-shadow { background: #eef; box-shadow: inset 2px 0 var(--accent); }
  .private-border { border-inline-start: 3px solid var(--accent); }
  .private-pseudo::before {
    content: ""; position: absolute; inset: 0 auto 0 0; width: 3px; background: var(--accent);
  }
  .private-dot::before {
    content: ""; position: absolute; top: 0; left: 0; width: 4px; height: 4px; background: var(--accent);
  }
  .private-card { border: 1px solid #aaa; border-top: 4px solid var(--accent); }
  .private-alert::after {
    content: ""; position: absolute; inset: 0 0 0 auto; width: 2px; background: var(--accent);
  }
  .private-inset-ring { box-shadow: inset 0 0 0 2px var(--accent); }
  button:focus-visible { outline: 2px solid var(--accent); box-shadow: inset -2px 0 var(--accent); }
</style>
<main id="private-scope">
  <a href="#current" aria-current="true" class="private-shadow">private-current</a>
  <div aria-selected="true" role="row" class="private-border private-pseudo">Selected</div>
  <article class="private-card">Card</article>
  <div role="alert" class="private-alert">Alert</div>
  <div aria-selected="true" role="row" class="private-dot">Dot</div>
  <a href="#other" aria-current="false" class="private-shadow">Other</a>
  <div aria-selected="true" role="row" class="private-inset-ring">Inset ring</div>
  <button autofocus aria-current="true">Focused</button>
  <button aria-current="true" style="outline: 2px solid #6150d3">Outlined</button>
</main>
""", encoding="utf-8")

        result = self.run_web(path, "--sizes", "400x640", "--selector", "#private-scope")
        signals = self.read_json(result)["runs"][0]["reviewSignals"]["accentEdges"]
        self.assertNotIn("private-", result.stdout)
        main = ":root > :nth-child(2) > :nth-child(1)"
        self.assertEqual([entry["selector"] for entry in signals], [
            main + f" > :nth-child({index})" for index in range(1, 5)
        ])
        current, row, card, alert = signals
        self.assertEqual([entry["kind"] for entry in signals], ["selected", "selected", "card", "alert"])
        self.assertGreater(current["fillDelta"], 0)
        self.assertEqual(current["cues"], [{"source": "inset-shadow", "side": "left", "thickness": 2}])
        self.assertEqual(row["cues"], [
            {"source": "border", "side": "left", "thickness": 3},
            {"source": "::before", "side": "left", "thickness": 3},
        ])
        self.assertEqual(card["borderSideCount"], 4)
        self.assertEqual(card["cues"], [{"source": "border", "side": "top", "thickness": 4}])
        self.assertEqual(alert["cues"], [{"source": "::after", "side": "right", "thickness": 2}])

    def test_web_nested_frames_require_close_visible_containment(self):
        path = self.fixture / "nested-frames.html"
        path.write_text("""<!doctype html>
<style>
  body { background: #fff; margin: 0; }
  main > * { box-sizing: border-box; width: 250px; margin: 10px; }
  .private-frame { border: 1px solid #777; padding: 8px; }
  .private-frame article { box-sizing: border-box; min-height: 48px; border: 1px solid #777; padding: 8px; }
  .private-frame .private-narrow { width: 40%; box-sizing: border-box; }
  .private-focus { display: block; padding: 8px; box-shadow: 0 0 0 2px #4123b7; }
</style>
<main>
  <section class="private-frame"><div><article>Tight matching frames</article></div></section>
  <section class="private-frame"><article class="private-narrow">Independent frame</article></section>
  <fieldset class="private-frame"><legend>Control group</legend><article>Meaningful boundary</article></fieldset>
  <section class="private-frame"><span class="private-focus">Inset focus decoration</span></section>
  <section class="private-frame" style="height: 24px; overflow: hidden;"><article>Clipped frame</article></section>
  <section class="private-frame" style="box-shadow: 0 0 0 2px #4123b7">Persistent ring</section>
</main>
""", encoding="utf-8")

        result = self.run_web(path, "--sizes", "400x640")
        signals = self.read_json(result)["runs"][0]["reviewSignals"]
        main = ":root > :nth-child(2) > :nth-child(1)"
        outer = main + " > :nth-child(1)"
        self.assertEqual(signals["nestedFrames"], [{
            "outerSelector": outer,
            "innerSelector": outer + " > :nth-child(1) > :nth-child(1)",
            "inset": {"top": 9, "right": 9, "bottom": 9, "left": 9},
        }])
        self.assertEqual(signals["redundantSeparation"], [])
        self.assertNotIn("private-", result.stdout)

    def test_web_redundant_selection_requires_distinct_cues_and_a_comparable_peer(self):
        path = self.fixture / "selection-cues.html"
        path.write_text("""<!doctype html>
<style>
  body { background: #fff; margin: 0; }
  section > * {
    position: relative; display: block; box-sizing: border-box;
    width: 220px; height: 32px; border: 1px solid transparent; padding: 4px;
  }
  .private-cues[aria-selected=true] { border-color: #777; background: #ece7ff; }
  .private-cues[aria-selected=true]::before {
    content: ""; position: absolute; top: 2px; bottom: 2px; left: 0; width: 3px; background: #4123b7;
  }
  .private-cues[aria-selected=false] span { visibility: hidden; }
  .private-rail[aria-selected=true] { box-shadow: inset 2px 0 #4123b7; }
  .private-frame[aria-selected=true] { border-color: #777 #777 #777 #4123b7; }
  .private-focused[aria-selected=true]:focus {
    outline: 3px solid #4123b7; background: #ece7ff; box-shadow: inset 2px 0 #4123b7;
  }
  .private-same { background: #ece7ff; border-color: #777; }
  .private-same[aria-selected=true] { box-shadow: 0 0 0 2px #4123b7; }
  .private-off-edge[aria-selected=true]::before {
    content: ""; position: absolute; top: 36px; left: 0; width: 3px; height: 24px; background: #4123b7;
  }
</style>
<main>
  <section role="listbox">
    <div role="option" aria-selected="true" class="private-cues">Full treatment <span aria-hidden="true" data-selection-indicator>✓</span></div>
    <div role="option" aria-selected="false" class="private-cues">Unselected <span aria-hidden="true" data-selection-indicator>✓</span></div>
  </section>
  <section role="listbox">
    <div role="option" aria-selected="true" class="private-rail">One cue</div>
    <div role="option" aria-selected="false" class="private-rail">Unselected</div>
  </section>
  <section role="listbox">
    <div role="option" aria-selected="true" class="private-cues">No comparable item</div>
    <div role="listitem" aria-selected="false" class="private-cues">Different role</div>
  </section>
  <section role="listbox">
    <div role="option" aria-selected="true" class="private-frame">One border treatment</div>
    <div role="option" aria-selected="false" class="private-frame">Unselected</div>
  </section>
  <section role="listbox">
    <div role="option" aria-selected="true" class="private-same">Shared frame and fill, plus ring</div>
    <div role="option" aria-selected="false" class="private-same">Unselected</div>
  </section>
  <section role="listbox">
    <div role="option" aria-selected="true" class="private-off-edge">Displaced pseudo</div>
    <div role="option" aria-selected="false" class="private-off-edge">Unselected</div>
  </section>
  <section role="listbox">
    <button role="option" autofocus aria-selected="true" class="private-focused">Focused</button>
    <button role="option" aria-selected="false" class="private-focused">Unselected</button>
  </section>
</main>
""", encoding="utf-8")
        result = self.run_web(path, "--sizes", "400x640")
        signals = self.read_json(result)["runs"][0]["reviewSignals"]
        main = ":root > :nth-child(2) > :nth-child(1)"
        group = main + " > :nth-child(1)"
        selected = group + " > :nth-child(1)"
        [entry] = signals["redundantSelection"]
        self.assertEqual(entry["selector"], selected)
        self.assertEqual(entry["comparisonSelector"], group + " > :nth-child(2)")
        self.assertEqual(entry["indicatorSelector"], selected + " > :nth-child(1)")
        self.assertEqual(entry["cues"], ["fill", "frame", "rail", "indicator"])
        self.assertEqual(entry["edges"], [{"source": "::before", "side": "left", "thickness": 3}])
        self.assertEqual(entry["borderSideCount"], 4)
        self.assertGreaterEqual(entry["fillDelta"], 8)
        self.assertEqual([edge["selector"] for edge in signals["accentEdges"]], [
            main + f" > :nth-child({index}) > :nth-child(1)" for index in range(1, 5)
        ])
        self.assertNotIn("private-", result.stdout)

    def test_web_pressed_item_rail_requires_a_matching_sibling(self):
        path = self.fixture / "pressed-rail.html"
        path.write_text("""<!doctype html>
<style>
  body { background: #29232c; }
  button {
    position: relative; display: block; box-sizing: border-box; border: 0;
    width: 220px; min-height: 68px; color: white; background: none;
  }
  button[aria-pressed=true] { background: #423339; }
  button[aria-pressed=true]::before {
    content: ""; position: absolute; inset: 16px auto 16px 0; width: 4px; background: #ffab8d;
  }
</style>
<main>
  <div role="group"><button aria-pressed="true">First mode</button><button aria-pressed="false">Second mode</button></div>
  <div><button aria-pressed="true">Standalone toggle</button></div>
</main>
""", encoding="utf-8")
        signals = self.read_json(self.run_web(path, "--sizes", "400x640"))["runs"][0]["reviewSignals"]
        [accent] = signals["accentEdges"]
        [selection] = signals["redundantSelection"]
        self.assertEqual(accent["kind"], "selected")
        self.assertEqual(accent["selector"], selection["selector"])
        self.assertEqual(accent["cues"], [{"source": "::before", "side": "left", "thickness": 4}])
        self.assertEqual(selection["cues"], ["fill", "rail"])

    def test_web_pseudo_border_rails_exclude_rings_invisible_edges_and_focus(self):
        path = self.fixture / "pseudo-border-rails.html"
        path.write_text("""<!doctype html>
<style>
  body { background: white; color: #111; }
  button, article {
    position: relative; display: block; box-sizing: border-box; border: 0;
    width: 230px; min-height: 68px; color: #111; background: white;
  }
  button[aria-pressed=true] { background: #e9f6f4; }
  button[aria-pressed=true]::before, article::after { content: ""; position: absolute; }
  button[aria-pressed=true]::before { inset: 0 auto 0 0; border-left: 4px solid #006d64; }
  article::after { inset: 0 0 auto; border-top: 3px solid #006d64; }
  .private-outline[aria-pressed=true]::before { inset: 0; border: 4px solid #006d64; }
  .private-ring[aria-pressed=true]::before { inset: 0; border: 0; outline: 4px solid #006d64; }
  .private-clear[aria-pressed=true]::before { border-color: transparent; }
  .private-short[aria-pressed=true]::before { inset: 0 auto auto 0; height: 10px; }
  .private-offscreen[aria-pressed=true]::before { inset: 100px auto auto 0; height: 34px; }
</style>
<main>
  <section><button aria-pressed="true">One</button><button aria-pressed="false">Two</button></section>
  <article>Card</article>
  <section>
    <button aria-pressed="true" class="private-outline">Frame</button>
    <button aria-pressed="true" class="private-ring">Ring</button>
    <button aria-pressed="true" class="private-clear">Transparent</button>
    <button aria-pressed="true" class="private-short">Too short</button>
    <button aria-pressed="true" class="private-offscreen">Displaced</button>
    <button aria-pressed="true" autofocus>Focused</button>
    <button aria-pressed="false">Unpressed</button>
  </section>
</main>
""", encoding="utf-8")
        signals = self.read_json(self.run_web(path, "--sizes", "400x840"))["runs"][0]["reviewSignals"]
        [button, card] = signals["accentEdges"]
        [selection] = signals["redundantSelection"]
        self.assertEqual(button["selector"], selection["selector"])
        self.assertEqual(selection["cues"], ["fill", "rail"])
        self.assertEqual(button["cues"], [{"source": "::before", "side": "left", "thickness": 4}])
        self.assertEqual(card["cues"], [{"source": "::after", "side": "top", "thickness": 3}])

    def test_web_primary_action_comparison(self):
        before = self.fixture / "action-before.html"
        after = self.fixture / "action-after.html"
        css = """
          button { position: absolute; top: 30px; left: 20px; }
          .secondary-match { display: none; top: 80px; }
        """
        markup = """
          <main><p>Measured region</p></main>
          <footer>
            <button class="action-private-selector primary">action-private-label</button>
            <button class="action-private-selector secondary-match">Other match</button>
          </footer>
        """
        before.write_text(f"<!doctype html><style>{css}</style>{markup}", encoding="utf-8")
        after.write_text(f"""<!doctype html><style>{css}
          .primary {{ left: 21px; }}
          @media (min-width: 400px) {{ .primary {{ left: 28px; top: 36px; }} }}
          @media (min-width: 500px) {{ .secondary-match {{ display: block; }} }}
          @media (min-width: 600px) {{ footer {{ display: none; }} }}
        </style>{markup}""", encoding="utf-8")
        selector = ".action-private-selector"
        result = self.run_web(
            before, "--sizes", "320x640,400x640,500x640,600x640", "--selector", "main",
            "--primary-selector", selector, "--compare-with", after,
        )
        self.assertNotIn("action-private-", result.stdout)
        self.assertNotIn(after.name, result.stdout)
        comparisons = {
            run["requestedWidth"]: run["primaryActionComparison"] for run in self.read_json(result)["runs"]
        }
        stable = comparisons[320]
        self.assertEqual(stable["status"], "stable")
        self.assertEqual(stable["tolerance"], 2)
        self.assertEqual(stable["first"]["status"], "measured")
        self.assertEqual(stable["second"]["status"], "measured")
        self.assertEqual(stable["delta"], {"x": 1, "y": 0, "distance": 1})
        shifted = comparisons[400]
        self.assertEqual(shifted["status"], "shifted")
        self.assertEqual(shifted["delta"], {"x": 8, "y": 6, "distance": 10})
        for width, reason in [(500, "ambiguous"), (600, "missing")]:
            comparison = comparisons[width]
            self.assertEqual(comparison["status"], "unverified")
            self.assertEqual(comparison["first"]["status"], "measured")
            self.assertEqual(comparison["second"], {"status": "unverified", "reason": reason})
            self.assertNotIn("delta", comparison)
        self.assert_error(self.run_web(before, "--primary-selector", selector), "--compare-with")
        self.assert_error(self.run_web(before, "--compare-with", after), "--primary-selector")


if __name__ == "__main__":
    unittest.main()
