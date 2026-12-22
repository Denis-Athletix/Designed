import AppKit

private final class FixtureButton: NSButton {
    override func accessibilityFrame() -> NSRect {
        // Use the view bounds so AppKit's extra accessibility padding cannot change the expected gaps.
        guard let window else { return super.accessibilityFrame() }
        return window.convertToScreen(convert(bounds, to: nil))
    }
}

let app = NSApplication.shared
app.setActivationPolicy(.accessory)

let window = NSWindow(
    contentRect: NSRect(x: 120, y: 180, width: 360, height: 170),
    styleMask: [.titled],
    backing: .buffered,
    defer: false
)
window.title = "fixture-private-window"
window.level = .floating

let content = NSView(frame: NSRect(x: 0, y: 0, width: 360, height: 170))
window.contentView = content

func addButton(_ name: String, frame: NSRect, enabled: Bool = true) {
    let button = FixtureButton(frame: frame)
    button.title = "fixture-private-\(name)"
    button.isBordered = false
    button.isEnabled = enabled
    content.addSubview(button)
}

addButton("first", frame: NSRect(x: 20, y: 100, width: 34, height: 20))
addButton("second", frame: NSRect(x: 61, y: 100, width: 48, height: 20))
addButton("third", frame: NSRect(x: 20, y: 35, width: 43, height: 30))
addButton("fourth", frame: NSRect(x: 51, y: 42, width: 42, height: 29))
addButton("disabled", frame: NSRect(x: 21, y: 37, width: 36, height: 20), enabled: false)

let textField = NSTextField(frame: NSRect(x: 155, y: 100, width: 160, height: 25))
textField.stringValue = "fixture-private-input"
content.addSubview(textField)

app.finishLaunching()
window.orderFrontRegardless()
let contentTop = window.convertToScreen(content.convert(content.bounds, to: nil)).maxY
let titleHeight = window.frame.maxY - contentTop
DispatchQueue.main.async {
    FileHandle.standardOutput.write(Data("\(titleHeight)\n".utf8))
}
app.run()
