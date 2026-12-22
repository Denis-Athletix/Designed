"""Exercise the AXe adapter with synthetic process and accessibility responses."""

import json
from pathlib import Path
import sys
import unittest
from unittest.mock import patch


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "designed" / "scripts"))
from ios_axe import AxeError, capture, snapshot
from ios_geometry import analyze


UDID = "A248CBBE-D405-412D-BDF6-C2FD2B7321E8"
BUNDLE = "com.example.app"
LAUNCHCTL = ["xcrun", "simctl", "spawn", UDID, "launchctl", "list"]
SERVICE = f"UIKitApplication:{BUNDLE}[83af][rb-legacy]"
LISTING = f"PID\tStatus\tLabel\n200\t0\t{SERVICE}\n".encode()
VIEWPORT = {"x": 0, "y": 0, "width": 402, "height": 874}
SECRET = "fixture-private-text"


def payload(children=None, **fields):
    root = {"type": "Application", "pid": 200, "frame": VIEWPORT, "children": children or [],
            "AXLabel": SECRET, "AXUniqueId": SECRET}
    root.update(fields)
    return json.dumps([root]).encode()


class IOSAxeTests(unittest.TestCase):
    def test_process_proof_precedes_and_follows_capture(self):
        other = f"199\t0\tUIKitApplication:{BUNDLE}.beta[22d1]\n".encode()
        root = payload([
            {"type": "Heading", "frame": VIEWPORT, "label": SECRET},
            {"type": "Button", "frame": {"x": 20, "y": 30, "width": 32, "height": 32,
                                          "untrusted": SECRET}, "enabled": True, "value": SECRET},
            {"type": SECRET, "frame": {"x": SECRET}, "enabled": SECRET, "identifier": SECRET},
        ])
        with patch("ios_axe.capture", side_effect=[LISTING + other, root, LISTING]) as run:
            normalized = snapshot(UDID, BUNDLE, executable=sys.executable, window_index=0)
        self.assertEqual([call.args[0] for call in run.call_args_list], [
            LAUNCHCTL, [sys.executable, "describe-ui", "--udid", UDID], LAUNCHCTL,
        ])
        self.assertNotIn(SECRET, json.dumps(normalized, allow_nan=False))
        report = analyze(normalized, min_target=44)
        self.assertEqual(report["window"], {"index": 0, "screenRect": VIEWPORT})
        self.assertIsNone(report["screenRect"])
        self.assertEqual([node["role"] for node in report["measurements"]], ["Heading", "Button", "Other"])
        self.assertEqual(report["measurements"][1]["flags"], ["smallTarget"])
        self.assertEqual(report["coverage"]["missingFrames"], 1)

    def test_process_lookup_fails_closed(self):
        listing_cases = [
            f"200 0 UIKitApplication:{BUNDLE}.beta[83af]\n".encode(),
            f"200 0 uikitapplication:{BUNDLE}[83af]\n".encode(),
            f"- 0 {SERVICE}\n".encode(),
            LISTING + f"210 0 UIKitApplication:{BUNDLE}[22d1]\n".encode(),
        ]
        for listing in listing_cases:
            with self.subTest(listing=listing), patch("ios_axe.capture", return_value=listing) as run:
                with self.assertRaisesRegex(AxeError, "exact app bundle ID"):
                    snapshot(UDID, BUNDLE, executable=sys.executable)
                self.assertEqual(run.call_count, 1)

    def test_changed_process_mismatched_foreground_and_malformed_root(self):
        cases = [
            ([LISTING, payload(), LISTING.replace(b"200", b"210")], "changed during"),
            ([LISTING, payload(pid=210), LISTING], "did not match"),
            ([LISTING, payload(pid=True), LISTING], "did not match"),
            ([LISTING, payload(type="Window"), LISTING], "did not match"),
            ([LISTING, payload(frame={}), LISTING], "no usable viewport"),
            ([LISTING, b"[{},{}]", LISTING], "one foreground application"),
            ([LISTING, SECRET.encode(), LISTING], "invalid accessibility data"),
        ]
        for responses, reason in cases:
            with self.subTest(reason=reason), patch("ios_axe.capture", side_effect=responses):
                with self.assertRaisesRegex(AxeError, reason) as error:
                    snapshot(UDID, BUNDLE, executable=sys.executable)
                self.assertNotIn(SECRET, str(error.exception))

    def test_synthetic_viewport_listing_and_limits(self):
        root = payload([{"type": "Button", "frame": VIEWPORT}] * 2)
        with patch("ios_axe.capture", side_effect=[LISTING, root, LISTING]):
            listing = snapshot(UDID, BUNDLE, list_windows=True, executable=sys.executable)
        self.assertEqual(listing, {"windows": [{"index": 0, "frame": VIEWPORT}]})
        with patch("ios_axe.capture", side_effect=[LISTING, root, LISTING]):
            report = snapshot(UDID, BUNDLE, limit=2, executable=sys.executable)
        self.assertEqual(len(report["nodes"]), 2)
        self.assertTrue(report["truncated"])
        with patch("ios_axe.capture", side_effect=[LISTING, root, LISTING]):
            report = snapshot(UDID, BUNDLE, limit=3, executable=sys.executable)
        self.assertFalse(report["truncated"])
        with patch("ios_axe.capture") as run:
            with self.assertRaisesRegex(AxeError, "index 0"):
                snapshot(UDID, BUNDLE, window_index=1, executable=sys.executable)
            with self.assertRaisesRegex(AxeError, "explicit executable path"):
                snapshot(UDID, BUNDLE, executable="axe")
            run.assert_not_called()

    def test_capture_discards_stderr_and_bounds_stdout(self):
        result = capture([sys.executable, "-c", "import sys; sys.stdout.write('safe'); sys.stderr.write('private')"],
                         timeout=5, byte_limit=4, stage="fixture")
        self.assertEqual(result, b"safe")
        with self.assertRaisesRegex(AxeError, "output limit"):
            capture([sys.executable, "-c", "print('private')"], timeout=5, byte_limit=4, stage="fixture")


if __name__ == "__main__":
    unittest.main()
