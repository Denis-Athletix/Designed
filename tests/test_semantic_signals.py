"""Browser regressions for semantic review signals."""

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed" / "scripts" / "measure-web.cjs"


def tabs(*, prefix, selected="first", shown="second", reverse=False, bad_id=False):
    def controls(panel):
        return "" if reverse else f'aria-controls="{prefix}-{panel}-panel"'

    def labelled(tab):
        return f'aria-labelledby="{prefix}-{tab}-tab"' if reverse else ""

    return f"""
<section id="{prefix}-scope">
  <div role="tablist">
    <button id="{prefix}-first-tab" role="tab" aria-selected="{str(selected == 'first').lower()}"
            {controls('first')}>private-semantic-first-label</button>
    <button id="{prefix}-second-tab" role="tab" aria-selected="{str(selected == 'second').lower()}"
            {controls('second')}>private-semantic-second-label</button>
  </div>
  <div role="tabpanel" id="{prefix}-first-panel" {labelled('first')} {'' if shown == 'first' else 'hidden'}>
    private-semantic-first-content
  </div>
  <div role="tabpanel" id="{prefix}-{'unknown' if bad_id else 'second'}-panel" {labelled('second')}
       {'' if shown == 'second' else 'hidden'}>private-semantic-second-content</div>
</section>
"""


def calendar(label, days, *, name="Calendar", weekdays=True):
    headers = "".join(f"<th scope=col>{day}</th>" for day in ("Sun", "Mon", "Tue", "Wed", "Thu", "Fri", "Sat"))
    rows = [days[start:start + 7] for start in range(0, len(days), 7)]
    cells = "".join("<tr>" + "".join(f"<td>{day}</td>" for day in row) + "</tr>" for row in rows)
    header = f"<thead><tr>{headers}</tr></thead>" if weekdays else ""
    return f"<table aria-label=\"{name + ' ' if name else ''}{label}\">{header}<tbody>{cells}</tbody></table>"


class SemanticSignalsTests(unittest.TestCase):
    def measure(self, content, *args):
        with TemporaryDirectory() as directory:
            fixture = Path(directory) / "fixture.html"
            fixture.write_text("<!doctype html><title>private-semantic-title</title>" + content, encoding="utf-8")
            executable = os.environ.get("DESIGNED_CHROMIUM_EXECUTABLE")
            browser_option = ["--executable", executable] if executable else []
            result = subprocess.run(
                ["node", RUNNER, *browser_option, fixture, "--sizes", "600x800", *args],
                cwd=ROOT, capture_output=True, text=True, timeout=90,
            )
            self.assertEqual(result.returncode, 0, result.stderr)
            self.assertNotIn(directory, result.stdout)
            self.assertNotIn("private-semantic-", result.stdout)
            return json.loads(result.stdout)["runs"][0]["reviewSignals"]

    def test_tabs_require_one_selected_tab_and_one_linked_displayed_panel(self):
        fixture = (
            tabs(prefix="private-semantic-mismatch", reverse=True)
            + tabs(prefix="private-semantic-match", shown="first")
            + tabs(prefix="private-semantic-broken-link", bad_id=True)
            + tabs(prefix="private-semantic-multiselect").replace('aria-selected="false"', 'aria-selected="true"')
            + tabs(prefix="private-semantic-two-panels").replace(" hidden>", ">")
        )
        mismatch, broken_link, multiselect, two_panels = self.measure(fixture)["tabPanelMismatches"]
        self.assertEqual(mismatch["status"], "mismatch")
        self.assertNotEqual(mismatch["selectedTabSelector"], mismatch["displayedTabSelector"])
        self.assertNotEqual(mismatch["expectedPanelSelector"], mismatch["displayedPanelSelector"])
        self.assertEqual(broken_link["reason"], "linked-panels-unresolved")
        self.assertEqual(multiselect["reason"], "selected-tab-unresolved")
        self.assertEqual(two_panels["reason"], "displayed-panel-unresolved")
        self.assertTrue(all(entry["status"] == "unverified" for entry in (broken_link, multiselect, two_panels)))

    def test_tab_links_respect_scope_and_require_visible_panel_evidence(self):
        fixture = tabs(prefix="private-semantic-fitted")
        scoped, = self.measure(fixture, "--selector", "[role=tablist]")["tabPanelMismatches"]
        self.assertEqual(scoped["reason"], "linked-panels-unresolved")
        hidden = fixture.replace(" hidden>", ' style="visibility: hidden">')
        mismatch, = self.measure(hidden)["tabPanelMismatches"]
        self.assertEqual(mismatch["status"], "mismatch")
        displaced = fixture.replace('id="private-semantic-fitted-second-panel"',
                                    'id="private-semantic-fitted-second-panel" style="margin-top:2000px"')
        unknown, = self.measure(displaced)["tabPanelMismatches"]
        self.assertEqual(unknown["reason"], "displayed-panel-unresolved")

    def test_month_lengths_and_gregorian_leap_boundaries(self):
        fixture = (
            calendar("November 2025", list(range(1, 32)), name="")
            + calendar("February 1900", list(range(1, 30)))
            + calendar("February 2000", list(range(1, 30)))
            + calendar("February 2024", list(range(1, 31)))
            + calendar("February 2025", list(range(1, 30)))
        )
        dates = self.measure(fixture)["impossibleCalendarDates"]
        self.assertTrue(all(date["status"] == "impossible" and date["evidence"] == "day-sequence" for date in dates))
        self.assertEqual([(date["year"], date["month"], date["day"], date["daysInMonth"]) for date in dates],
                         [(2025, 11, 31, 30), (1900, 2, 29, 28), (2024, 2, 30, 29), (2025, 2, 29, 28)])

    def test_adjacent_cells_and_explicit_date_labels(self):
        fixture = (
            calendar("January 2025", [29, 30, 31, *range(1, 32), 1], weekdays=False)
            + calendar("December 2024", [28, 29, 30, *range(1, 32), 1, 2])
            + calendar("February 2026", [*range(1, 29), *range(1, 15)])
            + calendar("March 2025", [26, 27, 28, 29, *range(1, 32)])
            + calendar("November 2025", [
                '<button aria-label="Friday, October 31, 2025" id="private-semantic-cell">31</button>',
                '<button aria-label="31 November 2025">31</button>',
                '<time datetime="2025-12-01">1</time>',
            ])
        )
        previous, explicit = self.measure(fixture)["impossibleCalendarDates"]
        self.assertEqual((previous["month"], previous["day"], previous["evidence"]), (2, 29, "day-sequence"))
        self.assertEqual((explicit["month"], explicit["day"], explicit["evidence"]), (11, 31, "explicit-date"))

    def test_calendar_recognition_and_unverified_boundaries(self):
        fixture = (
            calendar("November 2025", list(range(1, 32)), name="", weekdays=False)
            + calendar("November 2025", [30, 31])
            + calendar("November", [1, 2, 3])
            + '<div lang="fr">' + calendar("November 2025", [1, 2, 3]) + '</div>'
            + calendar("November 2025", ['<time datetime="2025-12-01">31</time>'])
        )
        dates = self.measure(fixture)["impossibleCalendarDates"]
        self.assertEqual([date["reason"] for date in dates], [
            "calendar-day-month-unresolved", "calendar-month-year-unresolved", "unsupported-calendar-language",
            "calendar-day-month-unresolved",
        ])
        self.assertTrue(all(date["status"] == "unverified" for date in dates))
        truncated, = self.measure(calendar("November 2025", list(range(1, 32))), "--limit", "15")[
            "impossibleCalendarDates"
        ]
        self.assertEqual(truncated["reason"], "incomplete-calendar-scope")


if __name__ == "__main__":
    unittest.main()
