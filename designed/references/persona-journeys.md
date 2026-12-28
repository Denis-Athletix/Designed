# Persona journeys

Use a persona journey to find where someone with a realistic goal hesitates, takes an unnecessary detour or cannot recover. Run a fresh session with one goal and one relevant constraint, such as keyboard-only use or a narrow phone. Choose the persona from the product's audience and task. Treat the outcome as simulated evidence and follow [Research](research.md) for validation with people.

## Give the reviewer a goal

Give the reviewer the starting route, the persona's goal, the observable outcome, safe test data and a time and action budget. Keep source code, prior traces, known solutions, expected click paths and earlier findings out of their context. Use a fresh independent reviewer when available within scope. Label a walk by the implementing agent as a self-review. If evidence or tooling is unavailable, say which part of the journey remains unverified.

Use the actual rendered interface in an authorized test fixture. Allow only the input methods the persona can use. Observe the UI, choose one action and observe the response. Follow what the interface tells the persona. Start from the normal entry point. For each relevant detour, record what was visible, the action taken and its effect. Count repeated attempts, excess scrolling, disorientation, waits and keyboard steps using observed actions. If the persona gets stuck, preserve that outcome and evidence. At consequential choices, record the deciding fact, where it first became visible, and any extra opens, returns or remembered values needed to make the choice. Report the actual cost for the sampled goal, even when the persona succeeds.

## Run in a local browser

The interactive runner accepts a JSON plan and a trusted local HTML fixture or loopback test URL. It starts a fresh Chromium session. It reads one JSON command per input line and writes one JSON event per output line. Use Node.js 18 or later and Playwright 1.48 or later.

```sh
node scripts/run-persona-journey.cjs --evidence-dir /tmp/article-persona plan.json http://localhost:3000/guide
```

```json
{
  "persona": "A reader who uses a keyboard and is new to this guide",
  "goal": "Find the relevant section on publishing a draft",
  "successCue": "The section heading is visible and its contents entry identifies it as current",
  "viewport": {"width": 390, "height": 844},
  "input": "keyboard",
  "maxActions": 30,
  "timeoutMs": 90000
}
```

The runner supports `keyboard`, `touch` and `pointer` input. The viewport is in CSS pixels. Send `{"op":"inspect","capture":true}` to sample currently visible text and controls, keyboard focus and scroll position. Treat control names as hints and use the screenshot to verify the current view. Scroll or move focus to reveal more content. The response includes an observation number and a screenshot filename when requested. Use that evidence when choosing the next action.

| Operation | Command fields |
|---|---|
| `inspect` | Optional boolean `capture`. |
| `press` | `key`, such as `Tab`, `Shift+Tab`, `Enter`, `Escape`, `PageDown` or an arrow key. |
| `type` | `text` for the currently focused editable field in keyboard mode. |
| `click`, `tap` | `target` with exact accessible `role` and `name`, or visible CSS pixel `x` and `y`. Use the operation permitted by the input mode. |
| `fill` | A named field `target` and disposable `text` in pointer or touch mode. |
| `choose` | A named native select `target` and its exact option `label` in pointer or touch mode. |
| `scroll` | Signed vertical distance in CSS pixels as `deltaY` in pointer or touch mode. Use an optional `point` with `x` and `y` to scroll a region. |
| `back`, `reload` | No additional fields. |
| `finish` | An `outcome` of `reached`, `partial` or `blocked`, a `summary`, and a list of `friction` entries with an `observation` number and a `note`. |

Inspect at least once after the final action. Include observed friction even if the persona ultimately reaches the goal. A report records the action sequence, input method, evidence, action counts and termination reason in `report.json`. The report preserves the reviewer's stated outcome. Verify functional requirements with [executable assertions](measurements.md#run-an-executable-web-journey). Use native or device-specific tools for behavior the Chromium fixture cannot reproduce.

Screenshots and transcripts may contain displayed information. Use disposable test data and store the evidence locally. Keep recipients, credentials, durable changes and production systems outside the run. Reproduce an important issue independently to distinguish interface friction from model targeting or tool behavior. Compare matched routes, goals, constraints and outcome cues when rechecking an improvement.
