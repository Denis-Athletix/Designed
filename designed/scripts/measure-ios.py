#!/usr/bin/env python3
"""Measure accessibility geometry on an already booted iOS Simulator."""

import argparse
import json
import math
import os
from pathlib import Path
import re
import shutil
import sys

sys.dont_write_bytecode = True

from ios_axe import AxeError, capture, snapshot
from ios_geometry import ROLE_NAMES, analyze


def simulator_uuid(value):
    if not re.fullmatch(r"[a-fA-F0-9]{8}(?:-[a-fA-F0-9]{4}){3}-[a-fA-F0-9]{12}", value):
        raise argparse.ArgumentTypeError("expected an explicit simulator UUID")
    return value.upper()


def bundle_id(value):
    if len(value) > 255 or not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9-]*(?:\.[a-zA-Z0-9-]+)*", value):
        raise argparse.ArgumentTypeError("expected a bundle ID such as com.example.app")
    return value


def window_index(value):
    if not re.fullmatch(r"[0-9]{1,4}", value):
        raise argparse.ArgumentTypeError("expected a nonnegative window index")
    return int(value)


def limit_count(value):
    count = window_index(value)
    if not 1 <= count <= 2000:
        raise argparse.ArgumentTypeError("expected a limit from 1 to 2000")
    return count


def positive_points(value):
    try:
        number = float(value)
    except ValueError:
        number = 0
    if not math.isfinite(number) or number <= 0:
        raise argparse.ArgumentTypeError("expected a finite positive size in points")
    return number


def role_name(value):
    role = ROLE_NAMES.get(value.casefold())
    if role is None:
        raise argparse.ArgumentTypeError("expected an XCUI role name such as Button or StaticText")
    return role


def arguments():
    parser = argparse.ArgumentParser(description=__doc__, allow_abbrev=False)
    parser.add_argument("--udid", required=True, type=simulator_uuid, help="booted iOS simulator UUID")
    parser.add_argument("--bundle-id", required=True, type=bundle_id, help="foreground app bundle ID")
    windows = parser.add_mutually_exclusive_group()
    windows.add_argument("--window", type=window_index, help="select the app viewport (index 0)")
    windows.add_argument("--list-windows", action="store_true", help="list the app viewport and its frame")
    parser.add_argument("--limit", type=limit_count, default=500,
                        help="maximum number of nodes visited (1–2000, default 500)")
    parser.add_argument("--role", type=role_name, help="filter by XCUI role name (case-insensitive)")
    parser.add_argument("--min-target", type=positive_points, metavar="POINTS",
                        help="report controls below this size in points")
    parser.add_argument("--axe", type=Path, metavar="PATH", help="path to the AXe executable")
    return parser.parse_args()


def is_executable(path):
    return path.is_file() and os.access(path, os.X_OK)


def locate_axe(explicit_path):
    configured = explicit_path if explicit_path is not None else os.getenv("DESIGNED_AXE")
    if configured:
        path = Path(configured).expanduser().resolve()
        if not is_executable(path):
            raise AxeError("the configured AXe path must point to an executable file")
        return path

    installed = shutil.which("axe")
    if installed:
        return Path(installed).resolve()

    mcp = shutil.which("xcodebuildmcp")
    if mcp:
        cli = Path(mcp).resolve()
        package = cli.parent.parent
        if package.name == "xcodebuildmcp" and cli.relative_to(package).parts == ("build", "cli.js"):
            bundled = package / "bundled" / "axe"
            if "_npx" not in bundled.parts and is_executable(bundled):
                return bundled
    raise AxeError("AXe was not found. Set --axe PATH or DESIGNED_AXE to a local AXe executable")


def check_simulator(udid, application):
    payload = json.loads(capture(["xcrun", "simctl", "list", "devices", "booted", "--json"],
                                 timeout=20, byte_limit=1024 * 1024, stage="simulator discovery"))
    for runtime, devices in payload["devices"].items():
        if not runtime.startswith("com.apple.CoreSimulator.SimRuntime.iOS-"):
            continue
        if any(device["udid"].upper() == udid and device["state"] == "Booted" for device in devices):
            capture(["xcrun", "simctl", "get_app_container", udid, application, "app"],
                    timeout=20, byte_limit=4096, stage="locating the specified app on the simulator")
            return
    raise AxeError("--udid must identify an already booted iOS simulator")


def main():
    args = arguments()
    try:
        executable = locate_axe(args.axe)
        check_simulator(args.udid, args.bundle_id)
        snapshot_data = snapshot(args.udid, args.bundle_id, window_index=args.window,
                                 list_windows=args.list_windows, limit=args.limit, executable=executable)
        if args.list_windows:
            report = {"bundle_id": args.bundle_id, "windows": snapshot_data["windows"]}
        else:
            report = analyze(snapshot_data, role=args.role, min_target=args.min_target)
            report["coordinateSpace"] = "AXe screen top-left"
        report.update(backend="axe", surface="syntheticViewport")
        print(json.dumps(report, indent=2, allow_nan=False))
    except AxeError as error:
        print(f"measure-ios: {error}", file=sys.stderr)
        return 1
    except (OSError, ValueError, KeyError, RuntimeError):
        print("measure-ios: could not prepare the AXe probe or read the measurement report", file=sys.stderr)
        return 1
    except KeyboardInterrupt:
        print("measure-ios: interrupted", file=sys.stderr)
        return 130
    return 0


if __name__ == "__main__":
    sys.exit(main())
