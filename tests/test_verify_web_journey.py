"""Regression tests for executable journey state, scope, and evidence."""

from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import subprocess
from tempfile import TemporaryDirectory
from threading import Thread
import unittest


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed/scripts/verify-web-journey.cjs"
FIXTURE = """<!doctype html>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<label>Quantity <input id="quantity" type="number" value="1"></label>
<button role="switch" aria-checked="false" id="express">Express</button>
<button id="save">Save quote</button>
<button id="reset">Reset</button>
<output data-testid="total">$25</output>
<p data-testid="error" hidden>Enter a positive quantity</p>
<p data-testid="saved" hidden></p>
<script>
const quantity = document.querySelector('#quantity');
const express = document.querySelector('#express');
const total = document.querySelector('output');
const error = document.querySelector('[data-testid=error]');
const saved = document.querySelector('[data-testid=saved]');
function renderPrice() {
  total.textContent = quantity.value > 0
    ? '$' + (Number(quantity.value) * 25 + (express.getAttribute('aria-checked') === 'true' ? 10 : 0))
    : 'Unavailable';
}
quantity.addEventListener('input', renderPrice);
express.addEventListener('click', () => {
  express.setAttribute('aria-checked', express.getAttribute('aria-checked') !== 'true');
  renderPrice();
});
document.querySelector('#save').addEventListener('click', () => {
  error.hidden = quantity.value > 0;
  saved.hidden = !error.hidden;
  saved.textContent = saved.hidden ? '' : 'Quote saved · ' + total.textContent;
});
document.querySelector('#reset').addEventListener('click', () => {
  quantity.value = '1';
  express.setAttribute('aria-checked', 'false');
  error.hidden = true;
  saved.hidden = true;
  renderPrice(); // reset price
});
</script>"""
FIELD = {"label": "Quantity"}
EXPRESS = {"role": "switch", "name": "Express"}
SAVE = {"role": "button", "name": "Save quote"}
RESET = {"role": "button", "name": "Reset"}
TOTAL = {"testId": "total"}
ERROR = {"testId": "error"}
SAVED = {"testId": "saved"}


def action(name, operation, target=None, value=None):
    step = {"name": name, "action": operation}
    if target is not None:
        step["target"] = target
    if value is not None:
        step["value"] = value
    return step


def expect(name, operation, target, value=None, capture=False):
    step = {"name": name, "expect": operation, "target": target}
    if value is not None:
        step["value"] = value
    if capture:
        step["capture"] = True
    return step


STEPS = [
    expect("Default visible amount", "in-viewport", TOTAL),
    expect("Default amount", "text", TOTAL, "$25"),
    action("Focus first field by keyboard", "press", value="Tab"),
    expect("First field reached", "focused", FIELD),
    action("Reach custom express switch", "press", value="Tab"),
    expect("Express switch reached", "focused", EXPRESS),
    action("Enable express from focus", "press", value="Space"),
    expect("Express is on", "attribute", EXPRESS, {"name": "aria-checked", "equals": "true"}),
    action("Clear quantity", "fill", FIELD, ""),
    action("Try invalid save", "click", SAVE),
    expect("Invalid input feedback", "visible", ERROR),
    expect("Invalid input creates no result", "hidden", SAVED),
    action("Reset from invalid state", "click", RESET),
    expect("Default amount after invalid input", "text", TOTAL, "$25"),
    expect("Previous error dismissed", "hidden", ERROR),
    action("Enter change", "fill", FIELD, "3"),
    action("Commit quote", "tap", SAVE),
    expect("Saved result", "text", SAVED, "Quote saved · $75", capture=True),
    action("Reset from saved state", "click", RESET),
    expect("Restored field", "value", FIELD, "1"),
    expect("Restored amount", "text", TOTAL, "$25"),
    expect("Previous result dismissed", "hidden", SAVED),
    action("Enter different quantity", "fill", FIELD, "2"),
    action("Save again", "click", SAVE),
    expect("New saved result", "text", SAVED, "Quote saved · $50"),
]


class WebJourneyTests(unittest.TestCase):
    def invoke(self, plan, source=FIXTURE, url=None, sizes="390x844,1280x800", evidence=False, result_check=None):
        with TemporaryDirectory(prefix="designed-journey-") as directory:
            root = Path(directory)
            (root / "fixture.html").write_text(source, encoding="utf-8")
            plan_path = root / "journey.json"
            plan_path.write_text(json.dumps(plan), encoding="utf-8")
            argv = ["node", str(RUNNER), "--timeout", "1200", "--sizes", sizes]
            browser = os.environ.get("DESIGNED_JOURNEY_CHROMIUM_EXECUTABLE") or os.environ.get(
                "DESIGNED_CHROMIUM_EXECUTABLE"
            )
            if browser:
                argv.extend(["--executable", browser])
            if evidence:
                argv.extend(["--evidence-dir", str(root / "captures")])
            run = subprocess.run([*argv, str(plan_path), url or str(root / "fixture.html")],
                                 cwd=ROOT, capture_output=True, text=True, timeout=90)
            if result_check:
                result_check(root, run)
            return run

    def test_state_and_keyboard_journey_runs_at_both_sizes(self):
        def check_captures(root, run):
            self.assertEqual(run.returncode, 0, run.stderr or run.stdout)
            for result in json.loads(run.stdout)["runs"]:
                self.assertEqual(result["status"], "passed")
                self.assertEqual(len(result["steps"]), len(STEPS))
                self.assertEqual(result["diagnostics"]["pageErrors"], 0)
                screenshot = root / "captures" / result["steps"][17]["screenshot"]
                self.assertTrue(screenshot.read_bytes().startswith(b"\x89PNG"))
                self.assertEqual(screenshot.stat().st_mode & 0o077, 0)
            self.assertNotIn("Quote saved · $75", run.stdout)

        self.invoke({"title": "Price journey", "steps": STEPS}, evidence=True, result_check=check_captures)

    def test_stale_amount_fails_even_when_the_input_resets(self):
        source = FIXTURE.replace("  renderPrice(); // reset price", "")
        steps = STEPS[:13] + STEPS[14:]
        run = self.invoke({"title": "Stale amount", "steps": steps}, source)
        self.assertEqual(run.returncode, 1, run.stderr)
        for result in json.loads(run.stdout)["runs"]:
            self.assertEqual(result["steps"][-2]["name"], "Restored field", result)
            self.assertEqual(result["steps"][-2]["status"], "passed")
            self.assertEqual(result["steps"][-1]["name"], "Restored amount")
            self.assertEqual(result["steps"][-1]["failure"], "assertion-unmet")

    def test_uncaught_runtime_error_fails_with_redacted_diagnostics(self):
        run = self.invoke({"title": "Runtime", "steps": [STEPS[0]]},
                          FIXTURE + "<script>throw Error('private fixture id')</script>", sizes="390x844")
        self.assertEqual(run.returncode, 1, run.stderr)
        self.assertNotIn("private fixture id", run.stdout)
        result = json.loads(run.stdout)["runs"][0]
        self.assertEqual(result["failure"], "uncaught-page-error")

    def test_rejects_remote_and_invalid_steps_before_browser_setup(self):
        valid = {"title": "Validation", "steps": [STEPS[0]]}
        run = self.invoke(valid, url="https://example.invalid/")
        self.assertEqual(run.returncode, 2)
        self.assertIn("loopback", run.stderr)
        broken = {"title": "Validation", "steps": [STEPS[0], {"name": "Untrusted operation", "action": "eval"}]}
        run = self.invoke(broken)
        self.assertEqual(run.returncode, 2)
        self.assertIn("Step 2", run.stderr)
        unchecked = {"title": "Unchecked reset", "steps": [STEPS[0], action("Reset", "click", RESET)]}
        run = self.invoke(unchecked)
        self.assertEqual(run.returncode, 2)
        self.assertIn("must end with an assertion", run.stderr)

    def test_loopback_paths_work_and_redirects_are_not_followed(self):
        requests = []

        class Handler(BaseHTTPRequestHandler):
            def log_message(self, *_):
                pass

            def do_GET(self):
                requests.append(self.path)
                if self.path == "/redirect":
                    self.send_response(302)
                    self.send_header("Location", "/disallowed")
                    self.end_headers()
                    return
                self.send_response(200)
                self.send_header("Content-Type", "text/html")
                self.end_headers()
                self.wfile.write(FIXTURE.encode())

        with ThreadingHTTPServer(("127.0.0.1", 0), Handler) as server:
            thread = Thread(target=server.serve_forever, daemon=True)
            thread.start()
            try:
                origin = f"http://127.0.0.1:{server.server_port}"
                journey = {"title": "Loopback", "steps": [STEPS[0]]}
                working = self.invoke(journey, url=origin + "/quote", sizes="390x844")
                redirect = self.invoke(journey, url=origin + "/redirect", sizes="390x844")
            finally:
                server.shutdown()
                thread.join()
        self.assertEqual(working.returncode, 0, working.stderr)
        self.assertEqual(redirect.returncode, 1, redirect.stderr)
        self.assertNotIn("/disallowed", requests)
        self.assertEqual(json.loads(redirect.stdout)["runs"][0]["diagnostics"]["blockedRedirects"], 1)


if __name__ == "__main__":
    unittest.main()
