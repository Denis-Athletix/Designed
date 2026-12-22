"""Geometry cues from a bounded, text-free XCUI window snapshot."""

from dataclasses import dataclass
from math import hypot, isfinite
from typing import NamedTuple, Optional, Tuple


MAX_NODES = 2000
MAX_DEPTH = 64
MAX_OVERLAPS = 8
INTERACTIVE_ROLES = frozenset("""
Button CheckBox ColorWell ComboBox DatePicker DecrementArrow DisclosureTriangle
IncrementArrow Key Link MenuButton MenuItem Picker PickerWheel PopUpButton RadioButton
SearchField SecureTextField SegmentedControl Slider Stepper Switch Tab TextField TextView
Toggle ToolbarButton
""".split())
SCROLL_ROLES = frozenset({"CollectionView", "ScrollView", "Table"})
SURFACE_ROLES = frozenset({"Alert", "Dialog", "Menu", "Popover", "Sheet"})
KNOWN_ROLES = INTERACTIVE_ROLES | SCROLL_ROLES | SURFACE_ROLES | frozenset("""
ActivityIndicator Any Application Browser Cell DockItem Drawer Grid Group Handle Heading HelpTag
Icon Image Keyboard LayoutArea
LayoutItem LevelIndicator Map Matte MenuBar MenuBarItem NavigationBar Other Outline
OutlineRow PageIndicator ProgressIndicator RadioGroup RatingIndicator
RelevanceIndicator Ruler RulerMarker ScrollBar SplitGroup Splitter StaticText StatusBar
StatusItem TabBar TabGroup TableColumn TableRow Timeline Toolbar TouchBar ValueIndicator
WebView Window
""".split())
ROLE_NAMES = {name.casefold(): name for name in KNOWN_ROLES}


class Rect(NamedTuple):
    x: float
    y: float
    width: float
    height: float

    @property
    def right(self):
        return self.x + self.width

    @property
    def bottom(self):
        return self.y + self.height

    @property
    def has_area(self):
        return self.width > 0 and self.height > 0

    def contains(self, other):
        return (self.x <= other.x and self.y <= other.y
                and self.right >= other.right and self.bottom >= other.bottom)

    def axis_gaps(self, other):
        return (max(self.x, other.x) - min(self.right, other.right),
                max(self.y, other.y) - min(self.bottom, other.bottom))


Path = Tuple[int, ...]


@dataclass(frozen=True)
class Node:
    path: Path
    role: str
    rect: Optional[Rect]
    enabled: Optional[bool]
    hittable: Optional[bool]
    clips: bool


@dataclass(frozen=True)
class Ancestry:
    scroll_area: Optional[Node] = None
    clips: Tuple[Node, ...] = ()
    surface: Path = (0,)
    disabled: bool = False
    incomplete: bool = False


def read_rect(raw):
    if not isinstance(raw, dict):
        return None
    coordinates = tuple(raw.get(key) for key in Rect._fields)
    # Leave room for finite coordinates and differences between rectangle edges.
    if not all(type(value) in (int, float) and abs(value) <= 1e100 for value in coordinates):
        return None
    rect = Rect(*coordinates)
    return rect if rect.width >= 0 and rect.height >= 0 else None


def read_node(raw):
    if not isinstance(raw, dict):
        return None
    path = raw.get("path")
    if (not isinstance(path, (list, tuple)) or not 1 <= len(path) <= MAX_DEPTH + 1
            or path[0] != 0 or any(type(index) is not int or not 0 <= index < MAX_NODES for index in path)):
        return None
    role = raw.get("role")
    enabled = raw.get("enabled")
    hittable = raw.get("hittable")
    return Node(tuple(path), ROLE_NAMES.get(role.casefold(), "Other") if isinstance(role, str) else "Other",
                read_rect(raw.get("rect")), enabled if type(enabled) is bool else None,
                hittable if type(hittable) is bool else None, raw.get("clipsToBounds") is True)


def rect_json(rect):
    return dict(rect._asdict()) if rect is not None else None


def bounds_flag(rect, container, suffix):
    if container.contains(rect):
        return None
    x, y = rect.axis_gaps(container)
    return ("outside" if x >= 0 or y >= 0 else "partiallyOutside") + suffix


def bounds_evidence(node, ancestry, window, screen):
    bounds = [(window, "Window"), (screen, "Screen")]
    bounds.extend((ancestor.rect, "ScrollArea" if ancestor.role in SCROLL_ROLES else "ClippingAncestor")
                  for ancestor in ancestry.clips)
    flags = []
    for container, suffix in bounds:
        if container is not None and container.has_area:
            flag = bounds_flag(node.rect, container, suffix)
            if flag and flag not in flags:
                flags.append(flag)
    return flags


def peer_evidence(node, candidates):
    nearest = None
    overlaps = []
    count = 0
    for peer in candidates:
        if (node.path == peer.path[:len(node.path)] or peer.path == node.path[:len(peer.path)]):
            continue
        x, y = node.rect.axis_gaps(peer.rect)
        if x < 0 and y < 0:
            count += 1
            if len(overlaps) < MAX_OVERLAPS:
                overlaps.append({"path": list(peer.path), "width": -x, "height": -y})
        gap = hypot(max(x, 0), max(y, 0))
        if nearest is None or gap < nearest["gap"]:
            nearest = {"path": list(peer.path), "gap": gap, "axisGaps": {"x": x, "y": y},
                       "edgeDeltas": {"left": peer.rect.x - node.rect.x, "top": peer.rect.y - node.rect.y,
                                      "right": peer.rect.right - node.rect.right,
                                      "bottom": peer.rect.bottom - node.rect.bottom}}
    return nearest, overlaps, count


def analyze(snapshot, role=None, min_target=None):
    """Return only allowlisted roles, numeric geometry, and capture coverage."""
    if min_target is not None and (type(min_target) not in (int, float) or min_target <= 0
                                   or (type(min_target) is float and not isfinite(min_target))):
        raise ValueError("Minimum target must be a finite positive number.")
    role = ROLE_NAMES.get(role.casefold(), "") if isinstance(role, str) else None
    window = read_rect(snapshot.get("windowRect"))
    screen = read_rect(snapshot.get("screenRect"))
    window_index = snapshot.get("window_index")
    if type(window_index) is not int or not 0 <= window_index < MAX_NODES:
        window_index = None

    raw_nodes = snapshot.get("nodes", [])
    inspected = min(len(raw_nodes), MAX_NODES)
    visited = snapshot.get("visited_count")
    omitted_frames = 0
    if type(visited) is int and inspected < visited <= MAX_NODES:
        omitted_frames = visited - inspected
        inspected = visited
    nodes = {}
    unreadable = 0
    for raw in raw_nodes[:MAX_NODES]:
        node = read_node(raw)
        if node is None or node.path in nodes:
            unreadable += 1
        else:
            nodes[node.path] = node

    ancestry_by_path = {(): Ancestry()}
    unknown_bounds = 0
    flags_by_path = {}
    candidate_groups = {}
    eligible = {}
    for path, node in sorted(nodes.items()):
        parent_path = path[:-1]
        parent = ancestry_by_path.get(parent_path)
        if parent is None:
            unreadable += 1
            parent = Ancestry(incomplete=True)
        ancestry_by_path[path] = Ancestry(
            scroll_area=node if node.role in SCROLL_ROLES else parent.scroll_area,
            clips=parent.clips + (node,) if node.clips or node.role in SCROLL_ROLES else parent.clips,
            surface=path if node.role in SURFACE_ROLES else parent.surface,
            disabled=parent.disabled or node.enabled is False,
            incomplete=parent.incomplete,
        )
        flags = bounds_evidence(node, parent, window, screen) if node.rect and node.rect.has_area else []
        flags_by_path[path] = flags
        if node.role not in INTERACTIVE_ROLES or node.enabled is not True or parent.disabled:
            continue
        if node.hittable is False or not node.rect or not node.rect.has_area or flags:
            continue
        if (not window or not window.has_area or parent.incomplete
                or any(not clip.rect or not clip.rect.has_area for clip in parent.clips)):
            unknown_bounds += 1
            continue
        group = (parent.surface, parent.scroll_area.path if parent.scroll_area else None)
        candidate_groups.setdefault(group, []).append(node)
        eligible[path] = group

    measurements = []
    for path, node in sorted(nodes.items()):
        if path == (0,) or (role is not None and node.role != role):
            continue
        parent = ancestry_by_path.get(path[:-1], Ancestry())
        flags = flags_by_path[path]
        nearest, overlaps, count = None, [], 0
        if path in eligible:
            nearest, overlaps, count = peer_evidence(node, candidate_groups[eligible[path]])
            if min_target is not None and min(node.rect.width, node.rect.height) < min_target:
                flags.append("smallTarget")
            if count:
                flags.append("overlap")
        relative = None
        if node.rect and window and window.has_area:
            relative = node.rect._replace(x=node.rect.x - window.x, y=node.rect.y - window.y)
        scroll_area = parent.scroll_area
        measurements.append({
            "path": list(path), "parent": list(path[:-1]), "role": node.role,
            "enabled": node.enabled, "hittable": node.hittable,
            "screenRect": rect_json(node.rect), "windowRect": rect_json(relative),
            "size": {"width": node.rect.width, "height": node.rect.height} if node.rect else None,
            "scrollArea": {"path": list(scroll_area.path), "screenRect": rect_json(scroll_area.rect)}
            if scroll_area else None,
            "flags": flags, "nearestPeer": nearest, "overlappingPeers": overlaps, "overlapCount": count,
        })

    interactive = [node for node in nodes.values() if node.role in INTERACTIVE_ROLES and node.path != (0,)]
    report = {
        "coordinateSpace": "XCUI screen top-left", "units": "points", "screenRect": rect_json(screen),
        "window": {"index": window_index, "screenRect": rect_json(window)},
        "coverage": {
            "inspected": inspected, "matched": len(measurements),
            "missingFrames": omitted_frames + sum(node.rect is None for node in nodes.values()),
            "emptyFrames": sum(node.rect is not None and not node.rect.has_area for node in nodes.values()),
            "unknownEnabled": sum(node.enabled is None for node in interactive),
            "unknownHittability": sum(node.hittable is None for node in interactive),
            "unknownBounds": unknown_bounds, "unreadableBranches": unreadable,
            "truncated": snapshot.get("truncated") is True or len(raw_nodes) > MAX_NODES,
        },
        "measurements": measurements,
    }
    if min_target is not None:
        report["minTarget"] = min_target
    return report
