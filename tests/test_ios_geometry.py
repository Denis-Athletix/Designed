"""Synthetic tests for XCUI geometry analysis without a simulator."""

import json
from pathlib import Path
import sys
import unittest


sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "designed" / "scripts"))
from ios_geometry import analyze, MAX_NODES


def rect(x, y, width, height):
    return {"x": x, "y": y, "width": width, "height": height}


WINDOW = rect(10, 20, 200, 190)


def node(path, bounds, role="Button", enabled=True, **attributes):
    return dict(path=[0, *path], role=role, rect=bounds, enabled=enabled, **attributes)


def snapshot(*nodes, **attributes):
    return dict(windowRect=WINDOW, window_index=1,
                nodes=[node([], WINDOW, "Window"), *nodes], **attributes)


def by_path(report):
    return {tuple(item["path"][1:]): item for item in report["measurements"]}


class IOSGeometryTests(unittest.TestCase):
    def test_coordinates_signed_gaps_and_role_filter(self):
        source = snapshot(node([0], rect(20, 40, 20, 20)),
                          node([1], rect(43, 44, 40, 30), "TextField"),
                          screenRect=rect(0, 0, 320, 480))
        result = analyze(source, role="button", min_target=30)
        self.assertEqual(result["units"], "points")
        self.assertEqual(result["window"], {"index": 1, "screenRect": WINDOW})
        self.assertEqual(result["screenRect"], rect(0, 0, 320, 480))
        self.assertEqual(result["minTarget"], 30)
        self.assertEqual(result["coverage"]["inspected"], 3)
        self.assertEqual(result["coverage"]["matched"], 1)
        button, = result["measurements"]
        self.assertEqual(button["parent"], [0])
        self.assertEqual(button["windowRect"], rect(10, 20, 20, 20))
        self.assertEqual(button["screenRect"], rect(20, 40, 20, 20))
        self.assertEqual(button["nearestPeer"], {
            "path": [0, 1], "gap": 3, "axisGaps": {"x": 3, "y": -16},
            "edgeDeltas": {"left": 23, "top": 4, "right": 43, "bottom": 14},
        })
        self.assertEqual(button["flags"], ["smallTarget"])
        self.assertIsNone(button["hittable"])
        untouched = analyze(source)
        self.assertNotIn("minTarget", untouched)
        self.assertEqual(by_path(untouched)[0,]["flags"], [])

    def test_peer_exclusions_and_overlap(self):
        source = snapshot(
            node([0], rect(20, 30, 30, 30)),
            node([0, 0], rect(22, 32, 4, 4)),
            node([1], rect(40, 50, 30, 30)),
            node([2], rect(24, 30, 30, 30), enabled=False),
            node([3], rect(25, 30, 30, 30), hittable=False),
            node([4], rect(9, 30, 30, 30)),
            node([5], rect(20, 23, 40, 40), "ScrollView"),
            node([5, 0], rect(21, 30, 30, 30)),
            node([6], rect(25, 30, 30, 30), enabled=None),
            node([7], rect(20, 30, 30, 30), "Group", enabled=False),
            node([7, 0], rect(21, 30, 5, 5)),
            node([8], rect(20, 30, 30, 30), "Alert"),
            node([8, 0], rect(21, 30, 5, 5)),
        )
        items = by_path(analyze(source, min_target=44))
        self.assertEqual(items[0,]["overlappingPeers"], [{"path": [0, 1], "width": 10, "height": 10}])
        self.assertEqual(items[0,]["overlapCount"], 1)
        self.assertEqual(items[0,]["nearestPeer"]["gap"], 0)
        self.assertIn("overlap", items[0,]["flags"])
        for path in [(2,), (3,), (4,), (6,), (7, 0)]:
            self.assertIsNone(items[path]["nearestPeer"])
            self.assertNotIn("smallTarget", items[path]["flags"])
        self.assertIn("partiallyOutsideWindow", items[4,]["flags"])
        self.assertEqual(items[5, 0]["scrollArea"]["path"], [0, 5])
        self.assertIsNone(items[5, 0]["nearestPeer"])
        self.assertIsNone(items[8, 0]["nearestPeer"])

    def test_clipping_and_unknown_bounds(self):
        source = snapshot(
            node([0], rect(20, 20, 100, 100), "CollectionView"),
            node([0, 0], rect(20, 60, 100, 100), "Table"),
            node([0, 0, 0], rect(20, 111, 30, 20)),
            node([0, 0, 1], rect(20, 70, 30, 20)),
            node([0, 0, 2], rect(50, 70, 30, 20)),
            node([1], rect(130, 40, 60, 60), "Group", clipsToBounds=True),
            node([1, 0], rect(132, 95, 20, 20)),
            node([2], None, "ScrollView"),
            node([2, 0], rect(20, 30, 20, 20)),
            node([3], rect(30, 30, 0, 20)),
            node([4, 0], rect(21, 30, 20, 20)),
            node([5], rect(145, 105, 10, 10)),
            screenRect=rect(10, 0, 140, 200), truncated=True,
        )
        report = analyze(source, min_target=44)
        items = by_path(report)
        self.assertIn("partiallyOutsideScrollArea", items[0, 0, 0]["flags"])
        self.assertIsNone(items[0, 0, 0]["nearestPeer"])
        self.assertEqual(items[0, 0, 1]["nearestPeer"]["gap"], 0)
        self.assertEqual(items[0, 0, 1]["overlapCount"], 0)
        self.assertIn("partiallyOutsideClippingAncestor", items[1, 0]["flags"])
        self.assertIn("partiallyOutsideScreen", items[5,]["flags"])
        self.assertIsNone(items[2, 0]["nearestPeer"])
        self.assertIsNone(items[4, 0]["nearestPeer"])
        self.assertTrue(report["coverage"]["truncated"])
        for name, value in {"missingFrames": 1, "emptyFrames": 1, "unknownBounds": 2,
                            "unreadableBranches": 1, "unknownHittability": 8}.items():
            self.assertEqual(report["coverage"][name], value, name)

    def test_sanitizes_private_and_malformed_values(self):
        private = "fixture-private-value"
        report = analyze(snapshot(
            node([0], {"x": private}, role=private, enabled=private, label=private,
                 identifier=private, hittable=private, text=private),
            node([1], rect(float("inf"), 22, 30, 20)),
            node([2], rect(True, 22, 30, 20)),
            node([private], rect(22, 22, 30, 20)),
            bundle_id=private, title=private, screenRect={"x": private},
        ))
        self.assertNotIn(private, json.dumps(report, allow_nan=False))
        self.assertIsNone(report["screenRect"])
        self.assertEqual(report["coverage"]["missingFrames"], 3)
        self.assertEqual(report["coverage"]["unreadableBranches"], 1)
        self.assertEqual(by_path(report)[0,]["role"], "Other")
        self.assertIsNone(by_path(report)[0,]["enabled"])
        for invalid in (True, "44", 0, float("nan"), float("inf")):
            with self.assertRaises(ValueError):
                analyze(snapshot(), min_target=invalid)

    def test_reports_total_overlaps_with_bounded_detail_and_traversal(self):
        peers = [node([i], rect(20, 30, 30, 30)) for i in range(12)]
        filler = [node([i], rect(20, 30, 30, 30), "StaticText") for i in range(12, MAX_NODES)]
        report = analyze(snapshot(*peers, *filler), role="Button")
        self.assertTrue(report["coverage"]["truncated"])
        self.assertEqual(report["coverage"]["inspected"], MAX_NODES)
        first = by_path(report)[0,]
        self.assertEqual(first["overlapCount"], 11)
        self.assertEqual(len(first["overlappingPeers"]), 8)
        self.assertEqual(first["nearestPeer"]["path"], [0, 1])


if __name__ == "__main__":
    unittest.main()
