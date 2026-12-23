"""Browser regressions for icon proportions, mobile menus, and calendar headers."""

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed" / "scripts" / "measure-web.cjs"


class NavigationSignalTests(unittest.TestCase):
    def measure(self, source, sizes="400x420"):
        with TemporaryDirectory(prefix="private-navigation-") as directory:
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

    def test_icon_height_compares_with_the_label_line_height(self):
        source = """
<style>
  body { font: 16px/24px sans-serif }
  button { display: flex; align-items: center; gap: 8px; font: inherit; line-height: normal }
  span { line-height: 24px }
</style>
<button><svg width="40" height="40" aria-hidden="true"></svg><span>private-large</span></button>
<button><svg width="24" height="24" aria-hidden="true"></svg><span>private-matching</span></button>
<button><svg width="8" height="8" aria-hidden="true"></svg><span>private-small</span></button>
<button><svg width="40" height="40" aria-hidden="true"></svg>private-normal</button>
<button><svg width="40" height="40" aria-hidden="true"></svg></button>
"""
        [signals] = self.measure(source)
        self.assertEqual(
            [(sample["iconHeight"], sample["lineHeight"]) for sample in signals["iconToLineHeightMismatch"]],
            [(40, 24), (8, 24)],
        )

    def test_mobile_menu_compares_peer_labels_and_respects_viewport(self):
        source = """
<style>
  ul { padding: 0; list-style: none }
  a { display: block; padding: 8px; text-decoration: none }
  a:has(svg) { display: flex; align-items: center; gap: 8px }
</style>
<nav aria-label="private-menu"><ul>
  <li><a href="#settings">private-settings</a></li>
  <li><a href="#support"><svg width="16" height="16" aria-hidden="true"></svg>private-support</a></li>
  <li><a href="#account">private-account</a></li>
  <li><a href="#notices">private-notices</a></li>
</ul></nav>
"""
        mobile, desktop = self.measure(source, "400x420,1000x420")
        [finding] = mobile["mobileMenuAlignment"]
        self.assertEqual((finding["peerCount"], finding["outlierCount"]), (3, 1))
        self.assertEqual(finding["outliers"][0]["offset"], 24)
        self.assertEqual(desktop["mobileMenuAlignment"], [])

    def test_mobile_menu_skips_intentionally_separate_columns(self):
        source = """
<style>
  ul { display: grid; grid-template-columns: 1fr 1fr; list-style: none; padding: 0 }
  a { display: block; padding: 8px }
</style>
<nav><ul>
  <li><a href="#one">private-one</a></li><li><a href="#two">private-two</a></li>
  <li><a href="#three">private-three</a></li><li><a href="#four">private-four</a></li>
</ul></nav>
"""
        [signals] = self.measure(source)
        self.assertEqual(signals["mobileMenuAlignment"], [])

    @staticmethod
    def calendar(scroll, sticky=False):
        days = "".join(
            "<tr>" + "".join(f"<td>{day}</td>" for day in range(start, start + 7)) + "</tr>"
            for start in (1, 8, 15, 22)
        )
        headers = "".join(f'<th scope="col"><span>{day}</span></th>' for day in "SMTWTFS")
        header_rule = "thead { position: sticky; top: 0; background: white }" if sticky else ""
        return f"""
<style>
  .viewport {{ width: 280px; height: 132px; overflow-y: auto }}
  table {{ border-spacing: 0; width: 100%; text-align: center; font: 16px/24px sans-serif }}
  th, td {{ height: 39px; padding: 0 }}
  {header_rule}
</style>
<div class="viewport"><table aria-label="Calendar February 2026">
  <thead><tr>{headers}</tr></thead><tbody>{days}</tbody>
</table></div>
<script>document.querySelector(".viewport").scrollTop = {scroll};</script>
"""

    def test_calendar_detects_weekday_headers_lost_while_scrolled(self):
        [signals] = self.measure(self.calendar(62))
        [finding] = signals["calendarHeaderVisibility"]
        self.assertEqual(finding["scrollTop"], 62)
        self.assertEqual((finding["visibleWeekdayCount"], finding["expectedWeekdayCount"]), (0, 7))
        self.assertGreaterEqual(finding["visibleDayCount"], 7)

    def test_calendar_does_not_flag_initial_or_sticky_headers(self):
        for source in (self.calendar(0), self.calendar(62, sticky=True)):
            with self.subTest(source=source):
                [signals] = self.measure(source)
                self.assertEqual(signals["calendarHeaderVisibility"], [])
