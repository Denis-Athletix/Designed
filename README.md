# Designed

Designed is a UI and UX review skill for Codex and Claude Code. Give it a screen and a task. It follows the user journey, shows where the interface gets in the way and proposes fixes you can verify.

**v0.1.0 · Public beta** · [Install](#try-it-in-a-project) · [Four before-and-after examples](examples/README.md) · [Review modes](#choose-a-review)

### Which gate should I walk to?

![Before and after a gate change on the same boarding pass](examples/boarding.png)

The flight moved from D8 to D12. The new pass puts the change beside the boarding time, where a passenger can find both at a glance. [See the review](examples/README.md#boarding-pass)

## Try it in a project

Open a terminal in the **project you want to review**. The installer requires Node.js 22.20.0 or later and npm. Check for an existing installation named `designed` before using the automatic confirmation flag.

```sh
npx --yes skills@1.12.1 add Denis-Athletix/Designed --skill designed --agent codex claude-code -y
```

For one agent, keep only its name after `--agent`. For a local checkout, replace `Denis-Athletix/Designed` with the absolute path to the repository root. To install manually, copy the entire [designed](designed/) directory into `.agents/skills/` for Codex or `.claude/skills/` for Claude Code. Keep the full directory, including `manifest.json`, together.

Start a new session in the target project. In Codex, select `$designed`. In Claude Code, invoke `/designed`. Then give the agent a prompt like this one.

> Audit the project search screen on desktop and mobile. Search for Atlas, apply the Archived filter and recover from zero results. Use sample data. Separate UX and UI findings. Show what you tested and wait for approval before editing.

You can also attach a screenshot. It can establish visual evidence. Interaction, recovery and keyboard behavior need a working interface or other direct evidence.

## Automatic updates

Each audit, focused review and verification checks the `main` branch of `Denis-Athletix/Designed` on GitHub. The updater uses Git and Python 3.10 or later. It runs from the installed skill when the agent starts the review. An intact installed copy can be replaced with the upstream files after they match the published manifest. A skill linked to a dedicated Designed checkout can update when the checkout is on a clean `main` and Git can fast-forward it. Modified installations and checkouts keep their local changes. If the network or update is unavailable, the review uses the installed version.

The publisher's new instructions and scripts can become active in your next review. Install Designed from this upstream only if you trust the repository to supply those files. Older installations without the updater need a one-time reinstall using the installation command above.

## More before and after examples

### Which uploads failed?

![Before and after an upload batch with two failures](examples/queue.png)

The original queue hides a row inside a tiny scroll area while half the panel sits empty. The revision shows all three files and explains which one to retry and which to replace. [See the recovery checks](examples/README.md#upload-queue)

During the same batch, the revised queue shows how much of the current file has uploaded. [See the active upload state](examples/README.md#while-uploads-are-active)

### How much did I keep this month?

![Before and after a cash flow dashboard redesign with the same figures](examples/cashflow.png)

The original dashboard gives three totals equal weight. The revision leads with June’s net cash flow of $4,280, up $640 from May’s $3,640. [See the dashboard checks](examples/README.md#cash-flow)

### Can I get back to my project in one click?

| Before | After |
| --- | --- |
| ![Atlas search with a closed Filters menu, zero projects and a No results message](examples/before.png) | ![Atlas search with the Archived filter shown, an explanation and a Show Atlas button](examples/after.png) |

[Try both search flows and read the audit](examples/README.md#project-search)

The first three comparisons are illustrative layouts with fictional data. The search example includes working HTML and keyboard checks.

## What you get

Designed ranks findings by task impact, risk, and exposure. It numbers findings continuously across **UX** and **UI** and gives a combined priority order when needed. Each finding includes severity, evidence, impact, a proposed change and a repeatable check. Coverage identifies tested states and gaps. After you approve specific items, ask the agent to implement them and verify the original findings.

- After the update check, every review runs [Platform Detection](designed/references/platforms.md#platform-detection). Designed checks the target in its actual runtime and reports tested surfaces, window sizes, and gaps. Hybrid apps require coverage of both the shell and embedded content when both are in scope.
- [Dashboard checks](designed/references/rules.md#dashboard-metrics) start with the reader's decision. They check comparable periods and definitions, then reconcile the headline figures with charts and detail records.

## Choose a review

These are prompts to the agent. You can specify a screen, task, device, state and scope in plain English.

| Prompt | Use it for |
| --- | --- |
| `designed quick` | The current screen, its main task and a sample of reachable states |
| `designed audit` | The default review of all screens and tasks in scope, including state coverage and Anti-Slop |
| `designed deep` | A project or feature inventory, high-risk combinations, full rule accounting and an independent coverage review |
| `designed ux` | Decisions, interruption, recovery and completion |
| `designed ui` | Visual hierarchy, readability, spacing, responsive layout and Anti-Slop |
| `designed states` | Empty, loading, populated, error, success and other applicable states |
| `designed anti-slop` | Repetitive or decorative patterns that interfere with the task |
| `designed polish` | Small visual refinements that preserve the structure |
| `designed accessibility` | Keyboard navigation, focus, semantics, contrast and motion |
| `designed stress-test` | Long content, crowded layouts and difficult state combinations |
| `designed consistency` | Comparable controls and patterns across screens |
| `designed verify` | Read-only rechecks by original finding number |

The [skill](designed/SKILL.md) draws on 152 rules and 18 [Anti-Slop checks](designed/references/anti-slop.md). The [UX research guide](designed/references/research.md) explains how to record observations, test hypotheses, reduce interview bias, and synthesize patterns without losing exceptions. The [Design Systems rulebook](designed/references/design-systems.md) covers shared tokens, themes, variant naming and coverage, adaptation to container width, and design handoff. [Media & Playback](designed/references/media.md) covers media controls, audio previews, live transcripts, and image magnification. A pattern becomes a finding only when the agent can explain its effect. A divider that keeps rows legible can stay.

## Verify audit coverage

Designed identifies the platform, components and states before selecting rules. [Component triggers](designed/references/passes.md#component-triggers) identify which states and behaviors to inspect, such as populated inputs and long option lists. In `quick`, `audit`, and `deep`, it plans and runs separate UI, UX and Anti-Slop passes. Each applicable check records a Passed, Failed or Unverified verdict with its evidence or the reason it could not run. A [local validator](designed/scripts/validate-audit.py) compares those results against the plan.

For each reviewed component, Designed records the visible defect or observation status, any conditional task risk, and the runtime test and its result or blocker. The [component evidence](designed/references/passes.md#component-evidence) stays visible when runtime access is missing.

For a [routine screenshot review](designed/references/screenshot-review.md), one guided review checks UI, UX and Anti-Slop. A fresh product designer reviews the original captures and user task independently. The local combiner preserves both inventories and groups findings with the same evidenced cause. It prioritizes visual hierarchy problems that impair the primary task and flags proposals that leave competing visual treatments in place.

Designed uses the product brief and available evidence to choose task scenarios, such as first use, repeated work or keyboard-only access. It checks what users must compare or remember at each decision. When requested, it reports [heuristic scores](designed/references/passes.md#heuristic-scores-on-request) with evidence and identifies unverified criteria.

For wider audits, the [independent coverage reviewer](designed/references/passes.md#independent-review) checks omissions and false positives. A separate [product designer review](designed/references/passes.md#product-designer-review) walks the task and looks for friction, missing support and workable alternatives. The report identifies any fallback self-review. Deep audits require independent coverage review for complete coverage.

Before delivering new findings, Designed records each candidate and validates that every retained finding appears in the report. It requires specific counterevidence to remove a confirmed defect. [Significant UX risks](designed/references/passes.md#significant-ux-risks) appear near the top with the potential consequence, condition, proposed fix and verification check. See [Reconcile](designed/references/passes.md#reconcile).

The coverage summary marks missing checks as **PARTIAL**. **COMPLETE** describes coverage of the declared scope and can include findings. After fixes, Designed runs the original checks again and records their new results. See the [coverage procedure](designed/references/audit.md).

Try a Quick audit of project search with the [sample plan](examples/audit/plan.json) and [sample report](examples/audit/report.json). Run this command from the repository root.

```sh
python3 designed/scripts/validate-audit.py examples/audit/plan.json examples/audit/report.json
```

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

The runner writes JSON and uses a fresh browser context. It flags local clipping, sidebar space for a complete record and its actions, and content overlap with fixed bottom navigation. It also flags unusual button sizes among peers, icon and text misalignment, and repeated sample values or images.

Additional checks flag floating labels over field values, actions outside their rows, obstructed open menus, and a carousel indicator that disagrees with its visible slide. Comparing two rendered states with `--primary-selector` and `--compare-with` can reveal shifts in neighboring elements. Further candidates cover icon scale, similar colors with distinct values, competing accents, mobile menu alignment, and weekday labels missing from a visible calendar. The runner can also detect unusual avatar proportions, dialog header collisions, and clipping under fixed size constraints. A multi-width run can compare corner action insets, and pixel sampling can reveal carousel control contrast issues on the visible slide or overlay text contrast issues at sampled video frames. The runner can also flag clipped sheet headers and selected options, shifts between onboarding steps, and hit areas that move during hover in a trusted fixture. Additional candidates cover clipped banner actions, custom list marker alignment, text contrast regressions between light and dark themes, and contrast loss in neighboring items during hover.

Check long button labels, fixed actions covering content, and decorative underlines that no longer fit their text. Compare multiple viewport widths to catch broken grid layouts.

Use `--explore-states` with a trusted local HTML fixture to compare geometry across native disclosure and form field states offline. Confirm automated signals against the rendered interface. See the [measurement guide](designed/references/measurements.md) for setup, limitations and privacy considerations.

## Development

See [Contributing](CONTRIBUTING.md) for validation and tests, [Changelog](CHANGELOG.md) for the release history and [MIT License](LICENSE) for reuse terms.
