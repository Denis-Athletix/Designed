#!/usr/bin/env swift

import AppKit
import ApplicationServices

private let usage = """
Usage:
  swift scripts/measure-macos.swift (--pid PID | --bundle-id ID) [options]
  swift scripts/measure-macos.swift --help

  --list-windows         List AX window indices and screen rectangles.
  --window INDEX         Select a zero-based window index from the list.
  --limit N              Inspect up to N descendants (default 500, maximum 2000).
  --role AXROLE          Report only this AX role, for example AXButton.
  --min-target POINTS    Flag actionable frames below this size on either axis.

Without --window, use the only window or the uniquely matching focused window.
Run with existing macOS Accessibility access. All accessibility queries are read-only.
"""

private struct Failure: Error {
    let message: String
    let status: Int32

    init(_ message: String, status: Int32 = 1) {
        self.message = message
        self.status = status
    }
}

private struct Options {
    var pid: pid_t?
    var bundleID: String?
    var windowIndex: Int?
    var listWindows = false
    var limit = 500
    var role: String?
    var minTarget: Double?

    init(_ arguments: [String]) throws {
        var index = 0
        var seen = Set<String>()
        while index < arguments.count {
            let option = arguments[index]
            guard seen.insert(option).inserted else { throw invalidArguments }
            index += 1
            if option == "--list-windows" {
                listWindows = true
                continue
            }
            guard index < arguments.count else { throw invalidArguments }
            let value = arguments[index]
            index += 1
            switch option {
            case "--pid":
                guard let number = pid_t(value), number > 0 else { throw invalidArguments }
                pid = number
            case "--bundle-id":
                guard !value.isEmpty, !value.hasPrefix("--") else { throw invalidArguments }
                bundleID = value
            case "--window":
                guard let number = Int(value), number >= 0 else { throw invalidArguments }
                windowIndex = number
            case "--limit":
                guard let number = Int(value), (1...2000).contains(number) else { throw invalidArguments }
                limit = number
            case "--role":
                guard knownRoles.contains(value) else { throw invalidArguments }
                role = value
            case "--min-target":
                guard let number = Double(value), number.isFinite, number > 0 else { throw invalidArguments }
                minTarget = number
            default:
                throw invalidArguments
            }
        }
        guard (pid != nil) != (bundleID != nil) else { throw invalidArguments }
        if listWindows && (windowIndex != nil || role != nil || minTarget != nil || seen.contains("--limit")) {
            throw invalidArguments
        }
    }

    func processID() throws -> pid_t {
        if let pid {
            guard let app = NSRunningApplication(processIdentifier: pid), !app.isTerminated else {
                throw Failure("No running application matches the requested PID.")
            }
            return pid
        }
        guard let bundleID else { throw invalidArguments }
        let matches = NSRunningApplication.runningApplications(withBundleIdentifier: bundleID)
            .filter { !$0.isTerminated && $0.bundleIdentifier == bundleID && $0.processIdentifier > 0 }
        guard matches.count == 1, let match = matches.first else {
            throw Failure(matches.isEmpty ? "No running application matches the exact bundle ID."
                : "Multiple running applications match the exact bundle ID. Use --pid.")
        }
        return match.processIdentifier
    }
}

private let invalidArguments = Failure("Invalid arguments. See --help.", status: 2)
private let permissionFailure = Failure("Accessibility access is not available to this process.")
private let actionableRoles: Set<String> = [
    "AXButton", "AXCheckBox", "AXColorWell", "AXComboBox", "AXDisclosureTriangle",
    "AXIncrementor", "AXLink", "AXMenuButton", "AXMenuItem", "AXPopUpButton",
    "AXRadioButton", "AXSlider", "AXSortButton", "AXSwitch", "AXTab", "AXTextArea",
    "AXTextField", "AXTimeField", "AXSearchField", "AXToggle", "AXDateField"
]
// AX providers can supply arbitrary role strings. Only defined names reach the report.
private let knownRoles = actionableRoles.union([
    "AXApplication", "AXBrowser", "AXBusyIndicator", "AXCell", "AXColumn", "AXDrawer",
    "AXGrid", "AXGroup", "AXGrowArea", "AXHandle", "AXHeading", "AXHelpTag", "AXImage",
    "AXLayoutArea", "AXLayoutItem", "AXLevelIndicator", "AXList", "AXMatte", "AXMenu",
    "AXMenuBar", "AXMenuBarItem", "AXOutline",
    "AXPopover", "AXProgressIndicator", "AXRadioGroup", "AXRelevanceIndicator", "AXRow",
    "AXRuler", "AXRulerMarker", "AXScrollArea", "AXScrollBar", "AXSheet",
    "AXSplitGroup", "AXSplitter", "AXStaticText", "AXSystemDialog", "AXTabGroup",
    "AXTable", "AXToolbar", "AXUnknown", "AXValueIndicator", "AXWebArea", "AXWindow"
])

private func attribute(_ element: AXUIElement, _ name: String) -> CFTypeRef? {
    var value: CFTypeRef?
    guard AXUIElementCopyAttributeValue(element, name as CFString, &value) == .success else { return nil }
    return value
}

private func axElement(_ value: CFTypeRef?) -> AXUIElement? {
    guard let value, CFGetTypeID(value) == AXUIElementGetTypeID() else { return nil }
    return unsafeBitCast(value, to: AXUIElement.self)
}

private func axValue(_ value: CFTypeRef?) -> AXValue? {
    guard let value, CFGetTypeID(value) == AXValueGetTypeID() else { return nil }
    return unsafeBitCast(value, to: AXValue.self)
}

private func frame(_ element: AXUIElement) -> CGRect? {
    guard let position = axValue(attribute(element, kAXPositionAttribute)),
          let size = axValue(attribute(element, kAXSizeAttribute)) else { return nil }
    var point = CGPoint.zero
    var dimensions = CGSize.zero
    guard AXValueGetValue(position, .cgPoint, &point),
          AXValueGetValue(size, .cgSize, &dimensions),
          point.x.isFinite, point.y.isFinite,
          dimensions.width.isFinite, dimensions.height.isFinite,
          dimensions.width >= 0, dimensions.height >= 0,
          (point.x + dimensions.width).isFinite, (point.y + dimensions.height).isFinite else { return nil }
    return CGRect(origin: point, size: dimensions)
}

private struct Rect: Encodable {
    let x: CGFloat
    let y: CGFloat
    let width: CGFloat
    let height: CGFloat

    init(_ frame: CGRect) {
        x = frame.minX
        y = frame.minY
        width = frame.width
        height = frame.height
    }
}

private struct Window: Encodable {
    let index: Int
    let screenRect: Rect?
}

private struct WindowList: Encodable {
    let coordinateSpace = "AX screen top-left"
    let units = "points"
    let windows: [Window]
    let truncated: Bool
}

private struct Coverage: Encodable {
    var inspected = 0
    var matched = 0
    var missingFrames = 0
    var unreadableBranches = 0
    var limits: [String] = []
    var truncated = false
}

private struct ScrollArea: Encodable {
    let path: String
    let screenRect: Rect?
}

private struct Element {
    let path: String
    let parent: String
    let role: String
    let enabled: Bool?
    let frame: CGRect?
    let scrollArea: ScrollArea?
    let clip: CGRect?
    let surface: String

    var actionable: Bool { actionableRoles.contains(role) }
}

private struct AxisGaps: Encodable {
    let x: CGFloat
    let y: CGFloat
}

private struct EdgeDeltas: Encodable {
    let left: CGFloat
    let top: CGFloat
    let right: CGFloat
    let bottom: CGFloat
}

private struct Peer: Encodable {
    let path: String
    let gap: CGFloat
    let axisGaps: AxisGaps
    let edgeDeltas: EdgeDeltas
}

private struct Overlap: Encodable {
    let path: String
    let width: CGFloat
    let height: CGFloat
}

private struct RectSize: Encodable {
    let width: CGFloat
    let height: CGFloat
}

private struct Measurement: Encodable {
    let path: String
    let parent: String
    let role: String
    let enabled: Bool?
    let screenRect: Rect?
    let windowRect: Rect?
    let size: RectSize?
    let scrollArea: ScrollArea?
    let flags: [String]
    let nearestPeer: Peer?
    let overlappingPeers: [Overlap]
    let overlapCount: Int
}

private struct Report: Encodable {
    let coordinateSpace = "AX screen top-left"
    let units = "points"
    let window: Window
    let coverage: Coverage
    let minTarget: Double?
    let measurements: [Measurement]
}

private func elements(_ element: AXUIElement, _ name: String, _ start: Int, _ length: Int) -> [CFTypeRef]? {
    var values: CFArray?
    guard AXUIElementCopyAttributeValues(element, name as CFString, start, length, &values) == .success else {
        return nil
    }
    return values as? [CFTypeRef]
}

private final class Snapshot {
    let options: Options
    let deadline = ProcessInfo.processInfo.systemUptime + 10
    var coverage = Coverage()
    var nodes: [Element] = []
    let batchSize = 16

    init(_ options: Options) { self.options = options }

    private func stopReason() -> String? {
        if ProcessInfo.processInfo.systemUptime >= deadline { return "time" }
        return coverage.inspected >= options.limit ? "elements" : nil
    }

    private func markLimit(_ reason: String) {
        coverage.truncated = true
        if !coverage.limits.contains(reason) { coverage.limits.append(reason) }
    }

    // AXChildren includes sheets and menus when they are exposed in this window's tree.
    func walk(_ element: AXUIElement, path: String = "0", depth: Int = 0,
              scrollArea: ScrollArea? = nil, clip: CGRect? = nil,
              surface: String = "0", ancestors: [AXUIElement] = []) {
        if ProcessInfo.processInfo.systemUptime >= deadline {
            markLimit("time")
            return
        }
        var count = 0
        let status = AXUIElementGetAttributeValueCount(element, kAXChildrenAttribute as CFString, &count)
        if status == .attributeUnsupported || status == .noValue { return }
        guard status == .success, count >= 0 else {
            coverage.unreadableBranches += 1
            return
        }
        guard count > 0 else { return }
        guard depth < 64 else {
            markLimit("depth")
            return
        }

        let ancestry = ancestors + [element]
        var start = 0
        while start < count {
            if let reason = stopReason() {
                markLimit(reason)
                return
            }
            let length = min(batchSize, count - start, options.limit - coverage.inspected)
            guard let children = elements(element, kAXChildrenAttribute, start, length), !children.isEmpty else {
                coverage.unreadableBranches += 1
                return
            }
            for (offset, value) in children.prefix(length).enumerated() {
                if let reason = stopReason() {
                    markLimit(reason)
                    return
                }
                coverage.inspected += 1
                guard let child = axElement(value), !ancestry.contains(where: { CFEqual($0, child) }) else {
                    coverage.unreadableBranches += 1
                    continue
                }

                let childPath = "\(path).\(start + offset)"
                let rawRole = attribute(child, kAXRoleAttribute) as? String
                let role = rawRole.flatMap { knownRoles.contains($0) ? $0 : nil } ?? "AXUnknown"
                let enabled = attribute(child, kAXEnabledAttribute) as? Bool
                let bounds = frame(child)
                let isSeparateSurface = ["AXSheet", "AXMenu", "AXPopover", "AXDrawer"].contains(role)
                let containingScrollArea = isSeparateSurface ? nil : scrollArea
                let containingClip = isSeparateSurface ? nil : clip
                let childSurface = isSeparateSurface ? childPath : surface
                if bounds == nil { coverage.missingFrames += 1 }
                nodes.append(Element(path: childPath, parent: path, role: role, enabled: enabled,
                                     frame: bounds, scrollArea: containingScrollArea,
                                     clip: containingClip, surface: childSurface))

                let isScrollArea = role == "AXScrollArea"
                let childScrollArea = isScrollArea
                    ? ScrollArea(path: childPath, screenRect: bounds.map(Rect.init))
                    : containingScrollArea
                var childClip = containingClip
                if isScrollArea, let bounds {
                    childClip = containingClip?.intersection(bounds) ?? bounds
                }
                walk(child, path: childPath, depth: depth + 1, scrollArea: childScrollArea,
                     clip: childClip, surface: childSurface, ancestors: ancestry)
            }
            // A short page can result from a window changing during the snapshot.
            if children.count != length {
                coverage.unreadableBranches += 1
                return
            }
            start += length
        }
    }

    func measurements(in window: CGRect) -> [Measurement] {
        let peers = nodes.filter { node in
            guard node.actionable, node.enabled == true, let bounds = node.frame, !bounds.isEmpty,
                  window.contains(bounds) else { return false }
            return node.clip?.contains(bounds) ?? true
        }
        return nodes.filter { options.role == nil || $0.role == options.role }.map { node in
            var flags: [String] = []
            var nearest: Peer?
            var overlaps: [Overlap] = []
            var overlapCount = 0
            if let bounds = node.frame {
                if node.actionable, node.enabled != false, let minimum = options.minTarget,
                   bounds.width < minimum || bounds.height < minimum {
                    flags.append("smallTarget")
                }
                appendBoundsFlag(for: bounds, in: window, suffix: "Window", flags: &flags)
                if let clip = node.clip {
                    appendBoundsFlag(for: bounds, in: clip, suffix: "ScrollArea", flags: &flags)
                }

                if node.actionable && node.enabled == true && !bounds.isEmpty && window.contains(bounds)
                    && (node.clip?.contains(bounds) ?? true) {
                    let prefix = node.path + "."
                    for peer in peers {
                        guard peer.path != node.path,
                              peer.surface == node.surface,
                              peer.scrollArea?.path == node.scrollArea?.path,
                              !peer.path.hasPrefix(prefix),
                              !node.path.hasPrefix(peer.path + "."),
                              let other = peer.frame else { continue }
                        let x = max(bounds.minX, other.minX) - min(bounds.maxX, other.maxX)
                        let y = max(bounds.minY, other.minY) - min(bounds.maxY, other.maxY)
                        if x < 0 && y < 0 {
                            overlapCount += 1
                            if overlaps.count < 8 {
                                overlaps.append(Overlap(path: peer.path, width: -x, height: -y))
                            }
                        }
                        let gap = hypot(max(x, 0), max(y, 0))
                        if gap < (nearest?.gap ?? .infinity) {
                            nearest = Peer(path: peer.path, gap: gap, axisGaps: AxisGaps(x: x, y: y),
                                           edgeDeltas: EdgeDeltas(left: other.minX - bounds.minX,
                                                                  top: other.minY - bounds.minY,
                                                                  right: other.maxX - bounds.maxX,
                                                                  bottom: other.maxY - bounds.maxY))
                        }
                    }
                    if overlapCount > 0 { flags.append("overlap") }
                }
            }
            return Measurement(path: node.path, parent: node.parent, role: node.role, enabled: node.enabled,
                               screenRect: node.frame.map(Rect.init),
                               windowRect: node.frame.map { Rect($0.offsetBy(dx: -window.minX, dy: -window.minY)) },
                               size: node.frame.map { RectSize(width: $0.width, height: $0.height) },
                               scrollArea: node.scrollArea, flags: flags, nearestPeer: nearest,
                               overlappingPeers: overlaps, overlapCount: overlapCount)
        }
    }
}

private func appendBoundsFlag(for bounds: CGRect, in container: CGRect, suffix: String, flags: inout [String]) {
    if !container.contains(bounds) {
        flags.append((container.intersection(bounds).isEmpty ? "outside" : "partiallyOutside") + suffix)
    }
}

private func writeJSON(_ report: some Encodable) throws {
    let encoder = JSONEncoder()
    encoder.outputFormatting = [.prettyPrinted, .sortedKeys]
    var output = try encoder.encode(report)
    output.append(0x0A)
    FileHandle.standardOutput.write(output)
}

private func run(_ options: Options) throws {
    guard AXIsProcessTrusted() else { throw permissionFailure }
    let pid = try options.processID()

    // A system-wide element sets this client's timeout for all AX messaging.
    let timeoutStatus = AXUIElementSetMessagingTimeout(AXUIElementCreateSystemWide(), 0.25)
    guard timeoutStatus == .success else { throw Failure("Could not configure the Accessibility timeout.") }
    let app = AXUIElementCreateApplication(pid)
    let snapshot = Snapshot(options)
    var count = 0
    let status = AXUIElementGetAttributeValueCount(app, kAXWindowsAttribute as CFString, &count)
    if status == .apiDisabled { throw permissionFailure }
    if status == .attributeUnsupported || status == .noValue || (status == .success && count == 0) {
        throw Failure("The application exposes no Accessibility windows.")
    }
    guard status == .success, count > 0 else { throw Failure("Could not read the application's Accessibility windows.") }

    if let index = options.windowIndex {
        guard index < count else { throw Failure("The requested window index is out of range. Use --list-windows.") }
        guard let window = elements(app, kAXWindowsAttribute, index, 1)?.first.flatMap(axElement) else {
            throw Failure("The requested Accessibility window could not be read.")
        }
        try measure(window, index: index, snapshot: snapshot)
        return
    }

    let windowLimit = 128
    let listedCount = min(windowLimit, count)
    var windows: [(Int, AXUIElement)] = []
    var start = 0
    while start < listedCount && ProcessInfo.processInfo.systemUptime < snapshot.deadline {
        let length = min(snapshot.batchSize, listedCount - start)
        guard let batch = elements(app, kAXWindowsAttribute, start, length), batch.count == length else { break }
        for (offset, item) in batch.enumerated() {
            if let window = axElement(item) { windows.append((start + offset, window)) }
        }
        start += length
    }

    if options.listWindows {
        guard !windows.isEmpty else { throw Failure("Could not read the application's Accessibility windows.") }
        var rows: [Window] = []
        for (index, window) in windows {
            if ProcessInfo.processInfo.systemUptime >= snapshot.deadline { break }
            rows.append(Window(index: index, screenRect: frame(window).map(Rect.init)))
        }
        try writeJSON(WindowList(windows: rows, truncated: rows.count < count))
        return
    }

    guard windows.count == count else {
        throw Failure("Could not read the complete window list. Use --list-windows and --window.")
    }
    if count == 1, let (index, window) = windows.first {
        try measure(window, index: index, snapshot: snapshot)
        return
    }
    if let focused = axElement(attribute(app, kAXFocusedWindowAttribute)) {
        let matches = windows.filter { CFEqual($0.1, focused) }
        if matches.count == 1, let (index, window) = matches.first {
            try measure(window, index: index, snapshot: snapshot)
            return
        }
    }
    throw Failure("The application has multiple Accessibility windows without a unique focused match. Use --list-windows and --window.")
}

private func measure(_ window: AXUIElement, index: Int, snapshot: Snapshot) throws {
    guard let bounds = frame(window), !bounds.isEmpty else {
        throw Failure("The selected Accessibility window has no usable frame.")
    }
    snapshot.walk(window)
    if snapshot.coverage.inspected == 0 && snapshot.coverage.unreadableBranches > 0 {
        throw Failure("Could not read the selected window's Accessibility children.")
    }
    let measurements = snapshot.measurements(in: bounds)
    snapshot.coverage.matched = measurements.count
    try writeJSON(Report(window: Window(index: index, screenRect: Rect(bounds)), coverage: snapshot.coverage,
                         minTarget: snapshot.options.minTarget, measurements: measurements))
}

do {
    let arguments = Array(CommandLine.arguments.dropFirst())
    if arguments == ["--help"] {
        print(usage)
    } else {
        try run(Options(arguments))
    }
} catch let failure as Failure {
    FileHandle.standardError.write(Data("measure-macos: \(failure.message)\n".utf8))
    exit(failure.status)
} catch {
    FileHandle.standardError.write(Data("measure-macos: Could not encode the geometry report.\n".utf8))
    exit(1)
}
