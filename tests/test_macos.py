"""Integration tests for the native macOS measurement command."""

import json
import os
from pathlib import Path
import selectors
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory
import time
import unittest
from unittest.mock import patch


ROOT = Path(__file__).resolve().parents[1]
SOURCE = ROOT / "designed" / "scripts" / "measure-macos.swift"
FIXTURE = ROOT / "tests" / "MacFixture.swift"
AX_UNAVAILABLE = "Accessibility access is not available to this process."


@unittest.skipUnless(sys.platform == "darwin" and shutil.which("swiftc"), "Requires macOS and swiftc")
class MacMeasurementTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        directory = TemporaryDirectory()
        cls.addClassCleanup(directory.cleanup)
        cls.build = Path(directory.name)
        cls.command = cls.compile(SOURCE)

    @classmethod
    def compile(cls, source):
        executable = cls.build / source.stem
        subprocess.run(
            ["swiftc", "-module-cache-path", cls.build / "modules", source, "-o", executable],
            check=True, timeout=90,
        )
        return executable

    def run_command(self, *args):
        return subprocess.run(
            [self.command, *args], cwd=ROOT, capture_output=True, text=True, timeout=10,
        )

    def read_json(self, result):
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertNotIn("fixture-private-", result.stdout)
        return json.loads(result.stdout)

    def assert_error(self, result, message):
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "")
        self.assertIn(message, result.stderr)
        self.assertNotIn("fixture-private-", result.stderr)

    def test_usage(self):
        help_result = self.run_command("--help")
        self.assertEqual(help_result.returncode, 0, help_result.stderr)
        self.assertIn("--list-windows", help_result.stdout)
        self.assertIn("--limit", help_result.stdout)
        for args in [
            (),
            ("fixture-private-path",),
            ("--pid", "abc", "--window", "0"),
            ("--pid", "1", "--window", "-1"),
            ("--pid", "1", "--window", "0", "--limit", "0"),
            ("--pid", "1", "--window", "0", "--min-target", "nan"),
        ]:
            with self.subTest(args=args):
                result = self.run_command(*args)
                self.assert_error(result, "Invalid arguments")
                self.assertEqual(result.returncode, 2)

    def test_window_geometry(self):
        access = self.run_command("--pid", str(os.getpid()), "--list-windows")
        if AX_UNAVAILABLE in access.stderr:
            self.skipTest(AX_UNAVAILABLE)
        fixture = self.compile(FIXTURE)
        with subprocess.Popen([fixture], stdout=subprocess.PIPE, text=True) as child:
            try:
                with selectors.DefaultSelector() as selector:
                    selector.register(child.stdout, selectors.EVENT_READ)
                    self.assertTrue(selector.select(timeout=10), "The AppKit fixture did not start")
                    ready = child.stdout.readline()
                    self.assertTrue(ready.strip(), "The AppKit fixture did not report its title bar height")
                    title_height = float(ready)

                target = ("--pid", str(child.pid))
                window = self.wait_for_window_geometry(target)
                self.assertEqual(window["screenRect"]["width"], 360)

                self.assert_geometry(target, window, title_height)
                limited = self.read_json(self.run_command(*target, "--window", "0", "--limit", "1"))
                self.assertEqual(limited["coverage"]["inspected"], 1)
                self.assertTrue(limited["coverage"]["truncated"])
                filtered = self.read_json(self.run_command(*target, "--window", "0", "--role", "AXButton"))
                self.assertEqual({item["role"] for item in filtered["measurements"]}, {"AXButton"})
                self.assert_error(self.run_command(*target, "--window", "1"), "window")
            finally:
                if child.poll() is None:
                    child.terminate()
                    try:
                        child.wait(timeout=5)
                    except subprocess.TimeoutExpired:
                        child.kill()
                        child.wait(timeout=5)

    def test_window_geometry_readiness_waits_for_frame(self):
        pending = {"index": 0}
        ready = {"index": 0, "screenRect": {"x": 120, "y": 100, "width": 360, "height": 198}}
        reports = [
            subprocess.CompletedProcess([], 0, json.dumps({"units": "points", "windows": [window]}), "")
            for window in (pending, ready)
        ]
        target = ("--pid", "123")
        with patch.object(self, "run_command", side_effect=reports) as command, patch("time.sleep"):
            self.assertEqual(self.wait_for_window_geometry(target), ready)
        self.assertEqual(command.call_count, 2)

    def wait_for_window_geometry(self, target):
        deadline = time.monotonic() + 5
        saw_window = False
        while True:
            result = self.run_command(*target, "--list-windows")
            if AX_UNAVAILABLE in result.stderr:
                self.skipTest(AX_UNAVAILABLE)
            if "no Accessibility windows" not in result.stderr:
                windows = self.read_json(result)
                if windows["windows"]:
                    self.assertEqual(windows["units"], "points")
                    self.assertEqual(len(windows["windows"]), 1)
                    window = windows["windows"][0]
                    self.assertEqual(window["index"], 0)
                    # AX can publish the window before its position and size are available.
                    if "screenRect" in window:
                        return window
                    saw_window = True
            if time.monotonic() >= deadline:
                if saw_window:
                    self.fail("Accessibility reported the synthetic AppKit window without a screen rectangle")
                self.fail("Accessibility did not report the synthetic AppKit window")
            time.sleep(0.1)

    def assert_geometry(self, target, window, title_height):
        result = self.run_command(*target, "--window", "0", "--min-target", "44")
        report = self.read_json(result)
        self.assertEqual(report["window"], window)
        self.assertEqual(report["units"], "points")
        self.assertFalse(report["coverage"]["truncated"])
        buttons = {
            (item["windowRect"]["x"], item["windowRect"]["width"]): item
            for item in report["measurements"]
            if item["role"] == "AXButton" and "windowRect" in item
        }
        first = buttons[20, 34]
        second = buttons[61, 48]
        third = buttons[20, 43]
        fourth = buttons[51, 42]
        disabled = buttons[21, 36]
        self.assertEqual(first["windowRect"], {
            "x": 20, "y": title_height + 50, "width": 34, "height": 20,
        })
        screen = window["screenRect"]
        self.assertEqual(first["screenRect"], {
            "x": screen["x"] + 20, "y": screen["y"] + title_height + 50,
            "width": 34, "height": 20,
        })
        self.assertEqual(first["nearestPeer"], {
            "path": second["path"],
            "gap": 7,
            "axisGaps": {"x": 7, "y": -20},
            "edgeDeltas": {"left": 41, "top": 0, "right": 55, "bottom": 0},
        })
        self.assertIn("smallTarget", first["flags"])
        self.assertFalse(disabled["enabled"])
        self.assertTrue({"smallTarget", "overlap"}.isdisjoint(disabled["flags"]))
        self.assertIn("overlap", third["flags"])
        self.assertEqual(third["overlappingPeers"], [{"path": fourth["path"], "width": 12, "height": 23}])
        self.assertTrue(any(item["role"] == "AXTextField" for item in report["measurements"]))


if __name__ == "__main__":
    unittest.main()
