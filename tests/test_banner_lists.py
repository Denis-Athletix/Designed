"""Browser regressions for in-banner actions and custom list markers."""

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed" / "scripts" / "measure-web.cjs"


class BannerListTests(unittest.TestCase):
    def measure(self, source, sizes="420x700"):
        with TemporaryDirectory(prefix="private-banner-list-") as directory:
            fixture = Path(directory) / "fixture.html"
            fixture.write_text("<!doctype html><title>private-title</title>" + source, encoding="utf-8")
            command = ["node", RUNNER, "--sizes", sizes]
            executable = os.environ.get("DESIGNED_CHROMIUM_EXECUTABLE")
            if executable:
                command.extend(["--executable", executable])
            result = subprocess.run(command + [fixture], cwd=ROOT, capture_output=True, text=True, timeout=90)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("private-", result.stdout)
        return [run["reviewSignals"] for run in json.loads(result.stdout)["runs"]]

    def test_banner_distinguishes_loss_from_responsive_reflow(self):
        narrow, wide = self.measure("""
<style>
  .notice { display: flex; gap: 16px; width: 100%; max-width: 650px; overflow: hidden }
  .notice span { flex: 0 0 255px }
  button { flex: 0 0 130px; height: 32px }
</style>
<aside role="status" class="notice" id="private-banner">
  <span>private-notice-text</span><button>private-banner-action</button>
</aside>
""", "320x500,620x500")
        [finding] = narrow["bannerActionOverflow"]
        self.assertEqual((finding["axis"], finding["edge"], finding["clipped"]), ("x", "right", True))
        self.assertGreater(finding["excess"], 70)
        self.assertEqual(wide["bannerActionOverflow"], [])

    def test_banner_uses_inner_clip_and_skips_scroll_and_popups(self):
        [signals] = self.measure("""
<style>
  [data-banner], header { width: 320px; margin: 12px 0 }
  .inner { display: flex; width: 130px; height: 30px; overflow: hidden }
  .inner a { display: block; flex: 0 0 190px; height: 28px }
  .scroll { overflow-x: auto }
  .layer { position: absolute; width: 360px }
</style>
<section data-banner><div class="inner"><a href="#private-anchor">private-link</a></div></section>
<section data-banner><div class="inner scroll"><a href="#private-anchor">private-scroll</a></div></section>
<section data-banner><button class="layer">private-floating-control</button></section>
<header role="banner"><div class="inner"><a href="#private-anchor">private-navigation</a></div></header>
""")
        [finding] = signals["bannerActionOverflow"]
        self.assertEqual(finding["excess"], 60)
        self.assertTrue(finding["clipped"])
        self.assertNotEqual(finding["selector"], finding["boundarySelector"])

    def test_banner_only_reports_anchored_absolute_action_if_clipped(self):
        [signals] = self.measure("""
<style>
  [data-banner] { width: 280px; height: 42px; margin: 14px; position: relative }
  .clipped { overflow: hidden }
  .action { position: absolute; inset: 6px -12px auto auto; height: 30px; width: 32px }
</style>
<div data-banner class="clipped">private-banner-one<button class="action">×</button></div>
<div data-banner>private-banner-two<button class="action">×</button></div>
""")
        [finding] = signals["bannerActionOverflow"]
        self.assertEqual((finding["axis"], finding["edge"], finding["excess"]), ("x", "right", 12))
        self.assertTrue(finding["clipped"])

    def test_marker_flags_wrap_under_bullet_and_shifts_along_first_line(self):
        [signals] = self.measure("""
<style>
  ul { width: 212px; padding: 0; margin: 0 0 14px; font: 16px/23px sans-serif }
  .custom { list-style: none }
  .list-marker { display: inline-block; width: 12px; height: 12px; border-radius: 50%;
    background: black; margin-inline-end: 10px }
  .fixed { display: flex; gap: 10px; align-items: flex-start }
  .fixed .list-marker { flex: 0 0 12px; margin: 4px 0 0 }
  .centered { align-items: center }
</style>
<ul class="custom"><li><span aria-hidden="true" class="list-marker"></span>private-text wraps under the marker and loses the intentional indentation.</li></ul>
<ul class="custom"><li class="fixed"><span aria-hidden="true" class="list-marker"></span><span>private-text keeps continuation lines together inside its own column.</span></li></ul>
<ul class="custom"><li class="fixed centered"><span aria-hidden="true" class="list-marker"></span><span>private-text centers the marker beside the full text and loses the first-line reference.</span></li></ul>
<ul><li>private-text with a native marker continues onto a second or third line.</li></ul>
<ul class="custom" dir="rtl"><li class="fixed"><span aria-hidden="true" class="list-marker"></span><span>عنوان طويل مع التفاف سليم ومحتوى إضافي يظهر في أكثر من سطر.</span></li></ul>
""")
        first, second = signals["listMarkerAlignment"]
        self.assertTrue(first["indentMisaligned"])
        self.assertGreater(first["largestIndentLoss"], 10)
        self.assertTrue(second["markerMisaligned"])
        self.assertFalse(second["indentMisaligned"])
        self.assertGreater(second["markerCenterOffset"], 10)

    def test_marker_skips_pseudo_element_and_content_blocks(self):
        [signals] = self.measure("""
<style>
  ul { width: 200px; padding: 0; font: 16px/23px sans-serif; list-style: none }
  .generated::before { content: "•"; margin-right: 10px }
  .list-marker { display: inline-block; width: 12px; height: 12px; background: black }
  p { margin: 0 0 4px }
</style>
<ul><li class="generated">private-text wraps after a generated marker and continues underneath.</li></ul>
<ul><li><span class="list-marker"></span><p>private-first-block intentionally uses its own start.</p><p>private-second-block uses another line.</p></li></ul>
""")
        self.assertEqual(signals["listMarkerAlignment"], [])
