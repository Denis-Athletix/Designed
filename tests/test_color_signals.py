"""Browser regressions for peer color and accent review signals."""

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed" / "scripts" / "measure-web.cjs"


class ColorSignalsTests(unittest.TestCase):
    def measure(self, content, *args):
        with TemporaryDirectory() as directory:
            fixture = Path(directory) / "fixture.html"
            fixture.write_text("<!doctype html><title>private-color-title</title>" + content, encoding="utf-8")
            executable = os.environ.get("DESIGNED_CHROMIUM_EXECUTABLE")
            browser_option = ["--executable", executable] if executable else []
            result = subprocess.run(
                ["node", RUNNER, *browser_option, fixture, "--sizes", "400x420", *args],
                cwd=ROOT, capture_output=True, text=True, timeout=90,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn(directory, result.stdout)
            self.assertNotIn("private-color-", result.stdout)
            return json.loads(result.stdout)["runs"][0]["reviewSignals"]

    def test_distinct_near_paints_on_equivalent_siblings(self):
        signals = self.measure("""
<style>
  body { background: white; font: 16px sans-serif; }
  button { background: #f2f2f2; color: #393939; border: 0; padding: 8px; }
  button:nth-child(2) { background: #f4f4f4; }
  p { color: #393939; }
  p:nth-child(2) { color: #3b3b3b; }
</style>
<main id="private-color-main">
  <button>private-color-first</button><button>private-color-second</button><button>Third</button>
  <section><p>First</p><p>Second</p><p>Third</p></section>
</main>
""")
        self.assertEqual({item["paint"] for item in signals["nearDuplicateColors"]}, {"foreground", "fill"})
        for item in signals["nearDuplicateColors"]:
            self.assertGreater(item["distance"], 0)
            self.assertEqual(sorted(item["sampleCounts"]), [1, 2])
            self.assertEqual(len(item["sampleSelectors"]), 2)
        self.assertEqual(signals["accentColorOveruse"], [])

    def test_spread_same_accent_across_unrelated_content_and_actions(self):
        signals = self.measure("""
<style>
  body { background: white; font: 16px sans-serif; }
  main { display: grid; gap: 10px; }
  h2 { background: none; color: #1455bf; margin: 0; }
  article, button { background: #1957bd; color: white; border: 0; padding: 10px; }
</style>
<main>
  <h2>private-color-heading</h2><article>Filter results</article><button>Submit</button>
  <p>Reference</p>
</main>
""")
        signal, = signals["accentColorOveruse"]
        self.assertEqual(signal["accentCount"], 3)
        self.assertEqual(signal["fillCount"], 2)
        self.assertEqual(signal["peerCount"], 4)
        self.assertEqual(len(signal["sampleSelectors"]), 3)

    def test_semantic_states_and_distinct_roles_are_kept_apart(self):
        signals = self.measure("""
<style>
  body { background: white; }
  button { color: #113389; border: none; padding: 9px; background: #f2f2f2; }
  button[aria-pressed=true] { background: #f4f4f4; }
  button[disabled] { background: #f3f3f3; }
  a { color: #1b55bd; }
  [role=status], [role=alert], [data-status] { background: #1957bf; color: white; }
  h2, p { color: #393939; }
  p { color: #3b3b3b; }
  .other-surface { background: #eaeaea; }
</style>
<main>
  <button>Run</button><button aria-pressed="true">Picked</button><button disabled>Unavailable</button>
  <section><a href="#one">One</a> <a href="#two">Two</a> <a href="#three">Three</a></section>
  <section><div role="status">One</div><div role="alert">Two</div><div data-status="ready">Three</div></section>
  <section><h2>Title</h2><p>Body</p><p class="other-surface">Different surface</p></section>
</main>
""")
        self.assertEqual(signals["nearDuplicateColors"], [])
        self.assertEqual(signals["accentColorOveruse"], [])

    def test_single_primary_action_and_offscreen_peers(self):
        signals = self.measure("""
<style>
  body { background: white; }
  button { padding: 10px; }
  .primary { background: #1455bf; color: white; }
  .scroller { width: 180px; height: 45px; overflow: auto; }
  .scroller button { display: block; height: 40px; margin-bottom: 14px; }
  .near { background: #1957bd; }
</style>
<main>
  <div><button class="primary">Primary</button><button>Cancel</button><button>Help</button></div>
  <div class="scroller"><button class="primary">One</button><button class="primary near">Two</button><button class="primary near">Three</button></div>
</main>
""")
        self.assertEqual(signals["nearDuplicateColors"], [])
        self.assertEqual(signals["accentColorOveruse"], [])
