# Designed

Designed is a UI and UX review skill for Codex and Claude Code. Give it a task and a screen. It follows the user journey, inspects the layout and proposes fixes you can verify. You decide which changes to make.

**v0.1.0 · Public beta** · [Example audit](examples/README.md) · [Measurement tools](designed/references/measurements.md) · [Contributing](CONTRIBUTING.md)

## Try it in a project

Open a terminal in the **project you want to review**. The installer requires Node.js 22.20.0 or later and npm. Check for an existing installation named `designed` before using the automatic confirmation flag.

```sh
npx --yes skills@1.12.1 add Denis-Athletix/Designed --skill designed --agent codex claude-code -y
```

For one agent, keep only its name after `--agent`. For a local checkout, replace `Denis-Athletix/Designed` with the absolute path to the repository root. To install manually, copy the entire [designed](designed/) directory into `.agents/skills/` for Codex or `.claude/skills/` for Claude Code. Keep `SKILL.md`, `references/` and `scripts/` together inside `designed/`.

Start a new session in the target project. In Codex, select `$designed`. In Claude Code, invoke `/designed`. Then give the agent a prompt like this one.

> Audit the project search screen on desktop and mobile. Search for Atlas, apply the Archived filter and recover from zero results. Use sample data. Separate UX and UI findings. Show what you tested and wait for approval before editing.

You can also attach a screenshot. It can establish visual evidence. Interaction, recovery and keyboard behavior need a working interface or other direct evidence.

## What a review looks like

| Before | After |
| --- | --- |
| ![Project search with a hidden filter and faint empty state](examples/before.png) | ![Project search with the active filter and a clear recovery action](examples/after.png) |

In this [sample audit](examples/README.md), the first finding explains why a search appears to fail. The second measures the readability of the message. The proposed fix keeps the query and lets users clear the filter in one step.

Designed numbers findings across **UX** and **UI**. Each finding includes severity, evidence, impact, a proposed change and a repeatable check. Coverage identifies tested states and gaps. After you approve specific items, ask the agent to implement them and verify the original findings.

## Choose a review

These are prompts to the agent. You can specify a screen, task, device, state and scope in plain English.

| Prompt | Use it for |
| --- | --- |
| `designed audit` | A full journey, visual review, state coverage and Anti-Slop pass |
| `designed ux` | Decisions, interruption, recovery and completion |
| `designed ui` | Visual hierarchy, readability, spacing, responsive layout and Anti-Slop |
| `designed states` | Empty, loading, populated, error, success and other applicable states |
| `designed anti-slop` | Repetitive or decorative patterns that interfere with the task |
| `designed polish` | Small visual refinements that preserve the structure |
| `designed accessibility` | Keyboard navigation, focus, semantics, contrast and motion |
| `designed stress-test` | Long content, crowded layouts and difficult state combinations |
| `designed consistency` | Comparable controls and patterns across screens |
| `designed verify` | Read-only rechecks by original finding number |

The [skill](designed/SKILL.md) draws on 134 rules and 18 [Anti-Slop checks](designed/references/anti-slop.md). A pattern becomes a finding only when the agent can explain its effect. A divider that keeps rows legible can stay.

## Optional measurements

The written review works without installing measurement tools. Use only trusted fixtures and authorized environments. For state changes, supply disposable test data. Keep live submissions, purchases and messages outside an audit.

| Input | Requirements |
| --- | --- |
| Web | Node.js 18+, Playwright or playwright-core and compatible Chromium |
| Screenshot | Python 3 and Pillow |
| macOS window | macOS, Swift and Accessibility access for the inspecting process |
| iOS Simulator | macOS, Xcode, Python 3, AXe and a booted test simulator |

From the repository root, try the web tool after installing its dependencies.

```sh
node designed/scripts/measure-web.cjs --sizes 390x844,1280x800 examples/before.html
```

The runner writes JSON and uses a fresh browser context. Confirm automated signals against the rendered interface. See the [measurement guide](designed/references/measurements.md) for setup, limitations and privacy considerations.

## Development

See [Contributing](CONTRIBUTING.md) for validation and tests, [Changelog](CHANGELOG.md) for the release history and [MIT License](LICENSE) for reuse terms.
