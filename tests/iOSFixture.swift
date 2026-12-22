import UIKit

@main
final class FixtureApp: UIResponder, UIApplicationDelegate {
    func application(
        _ application: UIApplication,
        configurationForConnecting session: UISceneSession,
        options: UIScene.ConnectionOptions
    ) -> UISceneConfiguration {
        let configuration = UISceneConfiguration(name: "Fixture", sessionRole: session.role)
        configuration.delegateClass = FixtureScene.self
        return configuration
    }
}

final class FixtureScene: UIResponder, UIWindowSceneDelegate {
    var window: UIWindow?

    func scene(
        _ scene: UIScene,
        willConnectTo session: UISceneSession,
        options connectionOptions: UIScene.ConnectionOptions
    ) {
        guard let windowScene = scene as? UIWindowScene else { return }
        let window = UIWindow(windowScene: windowScene)
        let controller = UIViewController()
        let content = UIView()
        content.backgroundColor = .systemBackground
        controller.view = content
        window.rootViewController = controller

        addButton("first", frame: CGRect(x: 20, y: 100, width: 34, height: 20), to: content)
        addButton("second", frame: CGRect(x: 61, y: 100, width: 48, height: 48), to: content)

        let input = UITextField(frame: CGRect(x: 20, y: 160, width: 180, height: 44))
        input.borderStyle = .roundedRect
        input.text = "fixture-private-value"
        input.accessibilityLabel = "fixture-private-input"
        content.addSubview(input)

        self.window = window
        window.makeKeyAndVisible()
    }

    private func addButton(_ name: String, frame: CGRect, to content: UIView) {
        let button = UIButton(type: .system)
        button.frame = frame
        button.setTitle("fixture-private-\(name)", for: .normal)
        button.accessibilityIdentifier = "fixture-private-identifier-\(name)"
        content.addSubview(button)
    }
}
