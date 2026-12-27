"""Browser regressions for mobile metadata and bounded persona discovery."""

import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
import unittest


ROOT = Path(__file__).resolve().parents[1]
SCRIPTS = ROOT / "designed" / "scripts"


class D17Tests(unittest.TestCase):
    def setUp(self):
        directory = TemporaryDirectory()
        self.addCleanup(directory.cleanup)
        self.work = Path(directory.name)
        self.fixture = self.work / "fixture.html"

    def invoke(self, script, args, lines=()):
        executable = os.environ.get("DESIGNED_CHROMIUM_EXECUTABLE")
        if script == "run-persona-journey.cjs":
            executable = os.environ.get("DESIGNED_JOURNEY_CHROMIUM_EXECUTABLE") or executable
        browser = ["--executable", executable] if executable else []
        return subprocess.run(
            ["node", SCRIPTS / script, *browser, *args],
            cwd=ROOT, input="".join(json.dumps(line) + "\n" for line in lines),
            capture_output=True, text=True, timeout=50,
        )

    def persona(self, fixture, commands, mode="keyboard", max_actions=15):
        self.fixture.write_text(fixture, encoding="utf-8")
        plan = self.work / "persona.json"
        plan.write_text(json.dumps({
            "persona": "First time reader", "goal": "Find the active section",
            "successCue": "Visible confirmation", "input": mode,
            "viewport": {"width": 390, "height": 400}, "maxActions": max_actions, "timeoutMs": 15000,
        }), encoding="utf-8")
        evidence = self.work / "evidence"
        result = self.invoke("run-persona-journey.cjs", ["--evidence-dir", evidence, plan, self.fixture], commands)
        self.assertEqual(result.returncode, 0, result.stderr or result.stdout)
        report = json.loads((evidence / "report.json").read_text())
        events = [json.loads(line) for line in result.stdout.splitlines()]
        return report, events, evidence

    def test_keyboard_only_walk_counts_actions_and_checks_evidence(self):
        report, events, evidence = self.persona("""<!doctype html>
<button>Home</button><button>Guide</button><a href="#target">Publishing</a>
<br><div style="height: 500px"></div><h2 id="target">Publishing a draft</h2>""", [
            {"op": "inspect", "capture": True},
            {"op": "click", "target": {"role": "link", "name": "Publishing"}},
            {"op": "press", "key": "Tab"}, {"op": "press", "key": "Tab"},
            {"op": "press", "key": "Tab"}, {"op": "press", "key": "Enter"},
            {"op": "inspect"},
            {"op": "finish", "outcome": "reached", "summary": "Opened the correct section",
             "friction": [{"observation": 99, "note": "Invalid reference"}]},
            {"op": "finish", "outcome": "reached", "summary": "Opened the correct section",
             "friction": [{"observation": 1, "note": "Reached guide navigation at the third Tab"}]},
        ], max_actions=5)
        self.assertEqual(events[0]["event"], "ready")
        self.assertEqual(report["counts"], {"actions": 5, "failedActions": 1, "tabs": 3, "scrolls": 0})
        self.assertNotIn("Publishing a draft", report["observations"][0]["visibleText"])
        self.assertIn("Publishing a draft", report["observations"][-1]["visibleText"])
        self.assertTrue(report["observations"][-1]["scrollY"] > 100)
        self.assertTrue((evidence / "observation-1.png").is_file())
        self.assertEqual(len([event for event in events if event["event"] == "error"]), 1)
        self.assertEqual(report["friction"][0]["observation"], 1)

    def test_visible_discovery_and_nested_scroll(self):
        report, events, _ = self.persona("""<!doctype html>
<main style="margin: 20px; height: 100px; overflow: auto; border: 1px solid">
<button>First</button><div style="height: 120px"></div>
<button onclick="document.querySelector('output').textContent = 'Confirmed'">Later</button>
</main><output>Waiting</output>""", [
            {"op": "inspect"},
            {"op": "tap", "target": {"role": "button", "name": "Later"}},
            {"op": "scroll", "deltaY": 140, "point": {"x": 55, "y": 55}},
            {"op": "inspect"},
            {"op": "tap", "target": {"role": "button", "name": "Later"}},
            {"op": "inspect"},
            {"op": "finish", "outcome": "reached", "summary": "Confirmed", "friction": []},
        ], "touch")
        initial, scrolled, complete = report["observations"]
        self.assertNotIn("Later", initial["visibleText"])
        self.assertNotIn("Later", [control["name"] for control in initial["controls"]])
        self.assertIn("Later", scrolled["visibleText"])
        self.assertIn("Confirmed", complete["visibleText"])
        self.assertEqual(report["actions"][0]["status"], "failed")
        self.assertEqual(scrolled["scrollY"], 0)
        self.assertEqual(events[-1]["counts"]["scrolls"], 1)

    def test_mobile_probe_verifies_rendered_metadata_and_preserves_privacy(self):
        self.fixture.write_text("""<!doctype html><style>
.timeMeta { font: 10px/11px sans-serif; color: #aaa; background: #fff }
.cut { display: block; width: 36px; overflow: hidden; white-space: nowrap; text-overflow: ellipsis }
</style>
<main><time class="timeMeta">fixture-private-timestamp</time>
<p data-metadata class="cut">fixture-private-metadata</p>
<p style="font-size: 9px">fixture-private-non-metadata</p>
<small hidden>fixture-private-hidden</small>
<figcaption style="font: 16px/25px sans-serif">fixture-private-caption</figcaption>
</main>""", encoding="utf-8")
        result = self.invoke("measure-web.cjs", ["--sizes", "390x844,800x844", self.fixture])
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("fixture-private", result.stdout)
        phone, desktop = json.loads(result.stdout)["runs"]
        candidates = phone["reviewSignals"]["mobileMetadataReadability"]
        self.assertEqual([row["role"] for row in candidates], ["timestamp", "metadata"])
        self.assertEqual(candidates[0]["signals"], ["compact-font", "low-text-contrast"])
        self.assertEqual(candidates[1]["signals"], ["possible-clipping"])
        self.assertEqual(desktop["reviewSignals"]["mobileMetadataReadability"], [])
