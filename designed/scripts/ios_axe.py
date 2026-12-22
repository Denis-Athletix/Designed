"""Read and normalize a foreground simulator viewport using an explicit AXe executable."""

import json
import os
from pathlib import Path
import re
import selectors
import signal
import subprocess
import time

from ios_geometry import MAX_DEPTH, MAX_NODES, ROLE_NAMES, read_rect, rect_json


class AxeError(Exception):
    """An AXe probe failure with a fixed, content-free message."""


def capture(command, *, timeout, byte_limit, stage):
    """Capture one bounded result in memory and discard command diagnostics."""
    deadline = time.monotonic() + timeout
    output = bytearray()
    try:
        with subprocess.Popen(command, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                              start_new_session=True) as process:
            try:
                with selectors.DefaultSelector() as selector:
                    selector.register(process.stdout, selectors.EVENT_READ)
                    while True:
                        remaining = deadline - time.monotonic()
                        if remaining <= 0 or not selector.select(remaining):
                            raise AxeError(f"{stage} timed out")
                        chunk = os.read(process.stdout.fileno(), min(65536, byte_limit + 1 - len(output)))
                        if not chunk:
                            break
                        output.extend(chunk)
                        if len(output) > byte_limit:
                            raise AxeError(f"{stage} exceeded the output limit")
                status = process.wait(timeout=max(0, deadline - time.monotonic()))
            except BaseException:
                try:
                    os.killpg(process.pid, signal.SIGKILL)
                except ProcessLookupError:
                    pass
                raise
            if status:
                raise AxeError(f"{stage} failed")
    except subprocess.TimeoutExpired:
        raise AxeError(f"{stage} timed out") from None
    except OSError:
        raise AxeError(f"could not run {stage}") from None
    return output


def app_service(udid, bundle_id):
    rows = capture(["xcrun", "simctl", "spawn", udid, "launchctl", "list"],
                   timeout=15, byte_limit=1024 * 1024, stage="simulator process lookup")
    prefix = f"UIKitApplication:{bundle_id}"
    exact_service = re.compile(re.escape(prefix) + r"(?:\[[^\[\]\s]+\])*")
    matches = []
    for line in rows.decode("utf-8", errors="replace").splitlines():
        fields = line.split()
        if len(fields) == 3 and exact_service.fullmatch(fields[2]):
            matches.append((fields[0], fields[2]))
    if len(matches) != 1 or not re.fullmatch(r"[1-9][0-9]{0,9}", matches[0][0]):
        raise AxeError("could not identify one running process for the exact app bundle ID")
    pid, label = matches[0]
    return int(pid), label


def root_element(payload, pid):
    try:
        roots = json.loads(payload)
    except (ValueError, RecursionError):
        raise AxeError("AXe returned invalid accessibility data") from None
    if not isinstance(roots, list) or len(roots) != 1 or not isinstance(roots[0], dict):
        raise AxeError("AXe did not return one foreground application")
    root = roots[0]
    if root.get("type") != "Application" or type(root.get("pid")) is not int or root["pid"] != pid:
        raise AxeError("AXe foreground application did not match the requested app process")
    viewport = read_rect(root.get("frame"))
    if viewport is None or not viewport.has_area:
        raise AxeError("AXe foreground application has no usable viewport frame")
    return root, rect_json(viewport)


def flatten(root, limit):
    nodes = []
    truncated = False

    def visit(element, path):
        nonlocal truncated
        if not isinstance(element, dict):
            raise AxeError("AXe returned an invalid accessibility node")
        source_role = element.get("type")
        role = ROLE_NAMES.get(source_role.casefold(), "Other") if isinstance(source_role, str) else "Other"
        enabled = element.get("enabled")
        nodes.append({"path": path, "role": role, "rect": rect_json(read_rect(element.get("frame"))),
                      "enabled": enabled if type(enabled) is bool else None})
        children = element.get("children", [])
        if not isinstance(children, list):
            raise AxeError("AXe returned an invalid accessibility branch")
        for index, child in enumerate(children):
            if len(nodes) >= limit or len(path) > MAX_DEPTH:
                truncated = True
                break
            visit(child, path + [index])

    visit(root, [0])
    return nodes, truncated


def snapshot(udid, bundle_id, *, window_index=None, list_windows=False, limit=500, executable=None):
    """Inspect the verified process and expose its synthetic viewport as index zero."""
    if window_index not in (None, 0):
        raise AxeError("AXe exposes one synthetic viewport at index 0")
    if type(limit) is not int or not 1 <= limit <= MAX_NODES:
        raise AxeError("AXe node limit must be between 1 and 2000")
    if not isinstance(executable, (str, os.PathLike)) or "/" not in os.fspath(executable):
        raise AxeError("AXe requires an explicit executable path")
    path = Path(executable).absolute()
    if not path.is_file() or not os.access(path, os.X_OK):
        raise AxeError("specified AXe path is not an executable file")

    process = app_service(udid, bundle_id)
    payload = capture([str(path), "describe-ui", "--udid", udid], timeout=30,
                      byte_limit=16 * 1024 * 1024, stage="AXe accessibility capture")
    if app_service(udid, bundle_id) != process:
        raise AxeError("the requested app process changed during AXe inspection")
    root, viewport = root_element(payload, process[0])
    if list_windows:
        return {"windows": [{"index": 0, "frame": viewport}]}

    nodes, truncated = flatten(root, limit)
    return {"window_index": 0, "windowRect": viewport, "nodes": nodes, "truncated": truncated}
