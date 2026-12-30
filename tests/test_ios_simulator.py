"""Opt-in integration test with a synthetic app on a booted test simulator."""

import json
import os
from pathlib import Path
import plistlib
import subprocess
import sys
from tempfile import TemporaryDirectory
import unittest
from uuid import UUID, uuid4


ROOT = Path(__file__).resolve().parents[1]
RUNNER = ROOT / "designed" / "scripts" / "measure-ios.py"
FIXTURE = ROOT / "tests" / "iOSFixture.swift"
TEST_UDID = os.environ.get("DESIGNED_TEST_UDID")
TEST_AXE = os.environ.get("DESIGNED_TEST_AXE")
SIMULATOR_TIMEOUT = 180


@unittest.skipUnless(TEST_UDID, "Set DESIGNED_TEST_UDID to an authorized, booted test simulator")
class IOSSimulatorTests(unittest.TestCase):
    def run_checked(self, *command, timeout=60):
        result = subprocess.run(command, capture_output=True, text=True, timeout=timeout)
        self.assertEqual(result.returncode, 0, result.stderr)
        return result

    def build_fixture(self, directory, bundle_id):
        app = Path(directory) / "DesignedFixture.app"
        app.mkdir()
        sdk = self.run_checked("xcrun", "--sdk", "iphonesimulator", "--show-sdk-path").stdout.strip()
        self.run_checked(
            "xcrun", "--sdk", "iphonesimulator", "swiftc", "-parse-as-library",
            "-module-name", "DesignedFixture",
            "-module-cache-path", str(Path(directory) / "modules"),
            "-sdk", sdk, "-target", "arm64-apple-ios17.0-simulator",
            str(FIXTURE), "-o", str(app / "DesignedFixture"),
        )
        with (app / "Info.plist").open("wb") as info:
            plistlib.dump({
                "CFBundleExecutable": "DesignedFixture",
                "CFBundleIdentifier": bundle_id,
                "CFBundleName": "DesignedFixture",
                "CFBundlePackageType": "APPL",
                "CFBundleShortVersionString": "1.0",
                "CFBundleSupportedPlatforms": ["iPhoneSimulator"],
                "CFBundleVersion": "1",
                "LSRequiresIPhoneOS": True,
                "MinimumOSVersion": "17.0",
                "UIApplicationSceneManifest": {
                    "UIApplicationSupportsMultipleScenes": False,
                    "UISceneConfigurations": {
                        "UIWindowSceneSessionRoleApplication": [{
                            "UISceneConfigurationName": "Fixture",
                            "UISceneDelegateClassName": "DesignedFixture.FixtureScene",
                        }],
                    },
                },
                "UIDeviceFamily": [1, 2],
                "UILaunchScreen": {},
            }, info)
        self.run_checked("codesign", "--force", "--sign", "-", str(app))
        return app

    def install_fixture(self, simctl, udid, app, bundle_id):
        uninstall = (*simctl, "uninstall", udid, bundle_id)
        try:
            try:
                self.run_checked(*simctl, "install", udid, str(app), timeout=SIMULATOR_TIMEOUT)
            except subprocess.TimeoutExpired:
                # CoreSimulator may finish installing after the simctl client times out.
                container = subprocess.run(
                    (*simctl, "get_app_container", udid, bundle_id, "app"),
                    capture_output=True, text=True, timeout=60,
                )
                if container.returncode != 0 or not container.stdout.strip():
                    raise
        except (AssertionError, subprocess.TimeoutExpired):
            # Attempt cleanup even if we could not confirm the fixture was installed.
            self.addCleanup(subprocess.run, uninstall, capture_output=True, timeout=SIMULATOR_TIMEOUT)
            raise
        self.addCleanup(self.run_checked, *uninstall, timeout=SIMULATOR_TIMEOUT)

    def read_report(self, command, *args):
        result = self.run_checked(*command, *args, timeout=300)
        self.assertNotIn("fixture-private-", result.stdout)
        self.assertNotIn("fixture-private-", result.stderr)
        return json.loads(result.stdout)

    def test_window_geometry(self):
        udid = str(UUID(TEST_UDID)).upper()
        bundle_id = f"local.designed.fixture.{uuid4().hex}"
        simctl = ("xcrun", "simctl")
        with TemporaryDirectory() as directory:
            app = self.build_fixture(directory, bundle_id)
            self.run_checked(*simctl, "bootstatus", udid, timeout=SIMULATOR_TIMEOUT)
            self.install_fixture(simctl, udid, app, bundle_id)
            self.run_checked(*simctl, "launch", udid, bundle_id, timeout=SIMULATOR_TIMEOUT)
            command = (sys.executable, str(RUNNER), "--udid", udid, "--bundle-id", bundle_id)
            if TEST_AXE:
                command += ("--axe", TEST_AXE)
            window_list = self.read_report(command, "--list-windows")
            self.assertEqual(len(window_list["windows"]), 1)
            window = window_list["windows"][0]
            self.assertEqual(window["index"], 0)
            self.assertGreater(window["frame"]["width"], 109)
            self.assertGreater(window["frame"]["height"], 204)

            report = self.read_report(command, "--window", "0", "--min-target", "44")
            self.assertEqual(report["units"], "points")
            self.assertEqual(report["window"]["screenRect"], window["frame"])
            self.assertFalse(report["coverage"]["truncated"])
            buttons = {
                item["windowRect"]["x"]: item
                for item in report["measurements"]
                if item["role"] == "Button" and item.get("windowRect")
            }
            first, second = buttons[20], buttons[61]
            self.assertEqual(first["windowRect"], {"x": 20, "y": 100, "width": 34, "height": 20})
            self.assertEqual(second["windowRect"], {"x": 61, "y": 100, "width": 48, "height": 48})
            self.assertEqual(first["nearestPeer"]["path"], second["path"])
            self.assertEqual(first["nearestPeer"]["gap"], 7)
            self.assertIn("smallTarget", first["flags"])
            self.assertNotIn("smallTarget", second["flags"])
            self.assertTrue(any(item["role"] == "TextField" for item in report["measurements"]))


if __name__ == "__main__":
    unittest.main()
