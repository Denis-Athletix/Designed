"""Browser regressions for responsive review signals."""

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed" / "scripts" / "measure-web.cjs"


class ResponsiveSignalTests(unittest.TestCase):
    def measure(self, source, sizes="420x520", *args):
        with TemporaryDirectory(prefix="private-responsive-") as directory:
            fixture = Path(directory) / "fixture.html"
            fixture.write_text("<!doctype html><title>private-title</title>" + source, encoding="utf-8")
            command = ["node", RUNNER, "--sizes", sizes, *args]
            executable = os.environ.get("DESIGNED_CHROMIUM_EXECUTABLE")
            if executable:
                command.extend(["--executable", executable])
            result = subprocess.run(command + [fixture], cwd=ROOT, capture_output=True, text=True, timeout=90)
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn("private-", result.stdout)
            self.assertNotIn("cornerSamples", result.stdout)
            return [run["reviewSignals"] for run in json.loads(result.stdout)["runs"]]

    def test_avatar_compares_visible_related_text_block(self):
        [signals] = self.measure("""
<style>
  body { font: 16px/20px sans-serif }
  .person { display: flex; align-items: center; gap: 10px; margin-bottom: 12px }
  .avatar, .picture { display: block; width: 36px; height: 36px; border-radius: 50% }
  .oversized { width: 96px; height: 96px }
</style>
<div class="person"><svg class="avatar oversized" aria-label="private-avatar"></svg>
  <div><div>private-name</div><div>private-role</div></div>
</div>
<div class="person"><svg class="avatar"></svg><div><div>private-name</div><div>private-role</div></div></div>
<div class="person"><svg class="picture oversized"></svg><div><div>private-name</div><div>private-role</div></div></div>
""")
        [finding] = signals["avatarTextProportion"]
        self.assertEqual(finding["avatarHeight"], 96)
        self.assertEqual(finding["lineCount"], 2)
        self.assertGreater(finding["ratio"], 1.9)

    def test_modal_uses_title_ink_and_visible_close_bounds(self):
        [signals] = self.measure("""
<style>
  [role=dialog] { position: relative; border: 1px solid; width: 320px; padding: 12px; margin: 12px }
  h2 { font: bold 24px/32px sans-serif; margin: 0 }
  .close { position: absolute; top: 12px; width: 32px; height: 32px }
  .obstructing .close { left: 100px }
  .clear .close { right: 12px }
</style>
<section class="obstructing" role="dialog" aria-modal="true" aria-labelledby="private-title-one">
  <header><h2 id="private-title-one">Review photo collection</h2><button class="close" aria-label="Close">×</button></header>
</section>
<section class="clear" role="dialog" aria-modal="true" aria-labelledby="private-title-two">
  <header><h2 id="private-title-two">Photo options</h2><button class="close" aria-label="Close">×</button></header>
</section>
<section class="obstructing" role="dialog" aria-modal="true" aria-labelledby="private-title-three">
  <header><h2 id="private-title-three">Review photo collection</h2><button class="close" aria-label="Help">?</button></header>
</section>
""")
        [finding] = signals["modalHeaderCollision"]
        self.assertGreater(finding["overlapWidth"], 20)
        self.assertGreater(finding["overlapHeight"], 10)

    def test_fixed_size_qualifies_observed_clipping(self):
        [signals] = self.measure("""
<style>
  .crop { margin: 12px; overflow: hidden; font: 16px/24px sans-serif; width: 64px; height: 32px; white-space: nowrap }
  .flow { overflow: auto }
  .ellipsis { text-overflow: ellipsis; white-space: nowrap }
  .unconstrained { width: auto; height: auto }
  .max-height { max-height: 20px; width: 120px; height: auto }
</style>
<article class="crop">private-long-unbreakable-value</article>
<article class="crop flow">private-long-unbreakable-value</article>
<article class="crop ellipsis">private-long-unbreakable-value</article>
<article class="crop unconstrained">Readable</article>
<article class="crop max-height">First line<br>Second line</article>
""")
        findings = signals["fixedSizeContentOverflow"]
        self.assertEqual([(item["axis"], item["constraint"]) for item in findings],
                         [("x", {"property": "width", "pixels": 64}),
                          ("y", {"property": "max-height", "pixels": 20})])

    def test_corner_action_insets_compare_matching_widths_and_schemes(self):
        [small_light, small_dark, wide_light, wide_dark] = self.measure("""
<style>
  article { position: relative; width: min(80vw, 480px); margin: 8px }
  img { display: block; width: 100%; height: 100px; background: #ccc }
  button { position: absolute; width: 28px; height: 28px; top: 10px; right: 10px }
  @media (min-width: 500px) { .drift button { right: 52px } }
</style>
<article class="private-card drift">
  <img alt="" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7">
  <button aria-label="Save">+</button>
</article>
<article>
  <img alt="" src="data:image/gif;base64,R0lGODlhAQABAIAAAAAAAP///yH5BAEAAAAALAAAAAABAAEAAAIBRAA7">
  <button aria-label="Save">+</button>
</article>
""", "360x440,640x440", "--scheme", "both")
        self.assertEqual(small_light["cornerActionDrift"], [])
        self.assertEqual(small_dark["cornerActionDrift"], [])
        for signals in (wide_light, wide_dark):
            [finding] = signals["cornerActionDrift"]
            self.assertEqual(finding["corner"], "top-right")
            self.assertEqual((finding["beforeWidth"], finding["afterWidth"]), (360, 640))
            self.assertEqual(finding["delta"], {"horizontal": 42, "vertical": 0})
