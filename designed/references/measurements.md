# Measurements

Measure relevant rendered checks during a UI review or verification when tools and evidence are available within scope. Use the original screen rule to decide which measurements matter. Use the authorized viewport, theme, content, and interaction state. Follow explicit no-code constraints. When a measurement is unavailable, complete the visual review and state the evidence gap.

## Rendered web page

Use [the web runner](../scripts/measure-web.cjs) for trusted HTML fixtures and authorized HTTP(S) pages that a fresh Chromium context can render. It needs Node.js 18 or later, an installed Playwright or playwright-core package, and a compatible Chromium browser. Use `--executable` when pointing to an installed browser. Run from the skill directory so the script paths resolve.

```sh
node scripts/measure-web.cjs --help
node scripts/measure-web.cjs --sizes 320x640,1280x800 --scheme both \
  --selector main --wait-for main /path/to/trusted-fixture/index.html
```

The runner opens a fresh browser context per size and scheme. Local fixtures run at an offline HTTP origin with relative assets inside the fixture directory. Remote pages use live networking. Use `--wait-for` when an element marks the intended state. A visible element, loaded fonts, and completed layout frames give a sample of that state. Verify the rendered content and state before drawing conclusions.

For a screen that requires an authorized existing browser session, use [the same read-only probe](../scripts/probe.js) if the browser tool supports page evaluation and the task allows it. Evaluate its function against the active document with `{ selector, minTarget, limit }` as needed. Leave the session and page state untouched. Use position-based locators and numeric evidence from the result. Keep private text, credentials, and page data out of output. Skip login actions. If the intended authenticated state is unavailable, record the gap and verify it when accessible.

The runner writes one JSON object with a `runs` array. Each run includes the viewport, scheme, horizontal page overflow, and measured elements. Read `httpStatus` to identify error responses and `fontsReady` to see whether fonts were loaded at measurement time. Read `inspected` and `truncated` before making a coverage claim. If needed, narrow the selector to inspect a specific region. When saving or reading a large result, use a bounded summary. For example, if `jq` is available, pipe the runner's stdout to this filter.

```sh
jq '.runs[] | {
  requestedWidth, requestedHeight, scheme, httpStatus, fontsReady, inspected,
  truncated, pageOverflowX,
  flagged: ([.measurements[] | select(.flags | length > 0) | {selector, flags, rect}] | .[:10])
}'
```

Compare rendered rectangles and computed styles for spacing, wrapping, overflow, clipping, and control size. Geometry is in CSS pixels. Use the nearest-control distance and overlap as cues and verify the actual interaction area. Treat contrast ratios as estimates for supported color layers. Check any missing ratio's reason and inspect the rendered background. Use screenshots or direct inspection for layered backgrounds, canvas, embedded frames, and shadow DOM when accessible. Use interaction checks for focus, keyboard access, and target behavior.

- **SURFACE-01** — Inspect `reviewSignals.nestedRadii` when directly nested surfaces should read as one group. For visible, painted parent and child surfaces, the probe checks corners with equal adjacent insets within measurement tolerance. It flags an inner radius more than 2 CSS pixels from the expected radius after subtracting the inset. It skips unsupported radii such as percentages and elliptical corners, transformed surfaces, and pill shapes. Confirm the intended relationship and the rendered corner before proposing a change.
- **SCREEN-03** — Inspect `reviewSignals.headingWrap` for headings whose last line contains one word of 1–5 graphemes after a line with multiple words. The probe skips explicit HTML breaks such as `<br>` and `<wbr>`. Check fit and meaningful breaks at the rendered width before proposing a change.

### Mobile metadata readability

Use `reviewSignals.mobileMetadataReadability` at widths up to 480 CSS pixels. The probe reports compact text roles such as timestamps, captions, units, hints and record metadata at the sampled viewport. Its candidates report computed font size, line height and possible clipping. Retest the exact state with varied values and enlarged text. A small caption can be legible and a larger low-contrast label can be hard to read. Confirm the candidate's role, necessity, actual clipping and contrast before proposing a change. Read the inspection limit and narrow the scope to a component when needed. File findings under SCREEN-03.

### Measure task placement

Use [SCREEN-02](screen.md#screen-02--spacing-alignment-and-responsive-layout) to choose the relevant `container`, `decision`, `action`, `feedback` and `recovery` targets. Each target takes a CSS selector for a single element. Specify the container and at least one other role.

```sh
node scripts/measure-web.cjs --sizes 390x844,1440x900 \
  --task-geometry '{"container":"main","decision":"#total","action":"#save"}' quote.html
```

Read `taskGeometry` for each sampled load. It reports viewport-relative bounds and content width in CSS pixels, scroll position, and the fraction of each box intersecting the viewport. Box intersections and text fragment intersections with an action are candidates for visual inspection. Position alone cannot show whether a user can discover content, whether elements obscure each other, or whether scrolling is appropriate. Check the matched capture and the usual scroll path. For interactive states, use a web journey `measure` step with the same selector object as its `value`. Omit its `target`. Read the geometry under that step. A missing, ambiguous or boxless target has unverified geometry.

### Run an executable web journey

Use [the journey runner](../scripts/verify-web-journey.cjs) to verify exact states and actions at each target width. Prefer existing project end-to-end tests when they already cover the journey. Use trusted HTML fixtures or a loopback test server backed by disposable test data. Keep production actions, shared data, user sessions and sensitive values out of these runs.

```sh
node scripts/verify-web-journey.cjs --sizes 390x844,1440x900 \
  --evidence-dir /tmp/quote-after journey.json http://localhost:3000/quote
```

Requires Node.js 18 or later, Playwright or playwright-core 1.48 or later, and compatible Chromium. Use `--executable` to select a local Chrome or Chromium installation. Each size uses a fresh context. The runner tests CSS viewport sizes and can issue touch events. Use an actual target device or device-specific context for tests that depend on mobile browser behavior.

Define a title and a sequence of uniquely named steps ending in an assertion. This example verifies a quantity, its dependent amount, and restoration of both after saving a test quote.

```json
{
  "title": "Reset a saved quote",
  "ready": {"content": {"testId": "quote-total"}, "action": {"role": "button", "name": "Save quote"}},
  "steps": [
    {"name": "Initial quantity", "expect": "value", "target": {"label": "Quantity"}, "value": "1"},
    {"name": "Enter quantity", "action": "fill", "target": {"label": "Quantity"}, "value": "3"},
    {"name": "Current total", "expect": "text", "target": {"testId": "quote-total"}, "value": "$75"},
    {"name": "Save the quote", "action": "click", "target": {"role": "button", "name": "Save quote"}},
    {"name": "Quote saved", "expect": "visible", "target": {"testId": "quote-saved"}, "capture": true},
    {"name": "Reset the quote", "action": "click", "target": {"role": "button", "name": "Reset"}},
    {"name": "Restored quantity", "expect": "value", "target": {"label": "Quantity"}, "value": "1"},
    {"name": "Recalculated total", "expect": "text", "target": {"testId": "quote-total"}, "value": "$25"},
    {"name": "Previous confirmation gone", "expect": "hidden", "target": {"testId": "quote-saved"}}
  ]
}
```

Supply optional `ready` content and action locators for expected initial content and the first visible, enabled control. The journey stops before its steps if startup errors occur or readiness fails. Include the real action in the journey to verify what it does.

Use one locator per step that interacts with or checks a target. Prefer `testId`, an exact accessible `label`, or `role` with exact accessible `name`. Use `css` for a stable selector when those are unavailable. Targets must resolve to a single element, except that `hidden` also permits absence, and `count` and `no-visible-text` may inspect multiple matches. Add `within` to restrict a target to one uniquely resolved record, such as `{"testId":"saved-amount","within":{"testId":"active-record"}}`. Assert the active record’s identity before checking its values or absence of stale content. Steps have one of these operations.

| Operation | Values |
|---|---|
| `action` | `click`, `tap`, `check` and `uncheck` take no value. `fill` and `select` take a string. `press` takes a key such as `Tab`, `Enter`, `Space` or `ArrowRight`. Omit its target to send the key to the current focus. `measure` takes the task geometry selector object. |
| `expect` | `visible`, `in-viewport`, `hidden`, `enabled`, `disabled`, `checked`, `unchecked` and `focused` take no value. `text` matches whole rendered text with whitespace normalized. `value` matches an exact control value. `attribute` takes `{"name":"aria-checked","equals":"true"}`. `count` takes an integer. `semantic-text` takes expected wording or a list of approved equivalents. `no-visible-text` takes no value. |

Use `semantic-text` to compare a complete fact with case and whitespace normalization across visible text fragments. Choose a target that represents that fact, such as the heading or the label and value for one field. Keep units in the expected result. Keep `text` for required exact wording and use `value` for control values. Check each fact within the active record and add a negative case with a matching neighbor and a mismatched current record. Use `no-visible-text` to check that obsolete text in a preview or other task region has disappeared. It checks rendered descendant text even when the target has no layout box. Inspect the render for clipping, occlusion, and generated content when they could affect the verdict.

For custom controls, reach the control with a page-level key press and assert focus before activating it. Then check the accessible state and the visible dependent value. Use `in-viewport` for an intentional first-view assertion before actions scroll the page. It checks at least 95% viewport intersection and visibility. Inspect captures to verify order, overlap and visual prominence.

For forms and calculators, use [UX-04](ux.md#ux-04--keep-progress-through-back-and-resume) to select the applicable cases. Run separate journeys from invalid input and successful save when restore is available from both. Check inputs, derived results and obsolete feedback after reset. Re-enter different data and assert the new committed result. Put the expected amount or count in the journey based on the fixture and product rule. This catches output that repeats an earlier result.

The command returns 0 when all steps pass, 1 when a journey fails, and 2 for setup problems. Read the JSON verdict, the first failed step per size and any uncaught page errors. Later steps in that viewport are skipped after a failure. Use `--evidence-dir` with a new directory to capture failures and steps marked with `"capture": true`. Reports include journey and step names, verdicts, optional geometry and evidence filenames. They omit field values, page text and console details. Use non-sensitive step names. Store optional screenshots privately.

Interpret the runner verdict using the [observable behavior checks](create-improve.md#verify-observable-behavior). A locator timeout can reflect a valid change in component structure. Resolve ambiguity against the live interface and rerun the same outcome with an appropriate locator or test tool. Keep the task assertion and any required interaction semantics. Mark the result **Unverified** if the available evidence cannot establish what a user would experience.

Local HTML runs its scripts offline and can read relative assets under the fixture directory. Keep the fixture in a directory containing only test assets. For a split local development setup, add explicit loopback origins with `--allow-origin` for the fixture API or assets. Use a direct test route. Loopback runs block HTTP redirects, third-party requests and service workers. Test flows that require sessions, streaming, popups, remote dependencies or redirects with the project's own authorized browser test harness.

### Content changes and responsive layout

- **BUTTON-02** — Inspect `reviewSignals.buttonLabelOverflow` with the longest supported action names. Compare the visible label with the intended action. Check wrapped text, icons and busy states separately.
- **UX-10** — Inspect `reviewSignals.fixedCtaObstruction` near the end of the scroll path. The probe estimates persistent coverage by opaque fixed actions in the lower half of the viewport, with at most one scrolling container. Confirm whether users can bring the covered item fully into view. Check translucent overlays separately. Repeat on a device with the keyboard open. A resized browser alone cannot verify keyboard clearance.
- **SCREEN-02** — Inspect `reviewSignals.decorativeUnderlineMismatch` when a painted line should follow the label. The probe compares one line of text with an adjacent strip, border or generated line. Change the label length before recommending a fix. Preserve deliberate short accents and check native text decorations visually.
- **SYSTEM-03** — Compare at least two distinct widths with `--sizes` and inspect `reviewSignals.responsiveGridBreaks` within the same color scheme. The runner compares each matching grid with the nearest sampled width where it fit. Inspect direct items that extend horizontally beyond the grid or overlap another automatically placed item by more than 4 CSS pixels. Review scrollable grids and intentional overlays separately. A change in column count alone is expected.
- **UX-12** — Inspect `reviewSignals.disclosureSiblingDisplacement` with `--explore-states` on a trusted local fixture. In simple block layouts, the runner allows following siblings to move down by the height gained by the disclosure. It reports additional horizontal or vertical movement above 2 CSS pixels. Verify custom accordions and animated cards separately.

### Selected tabs and calendar dates

- **TAB-01** — Read `reviewSignals.tabPanelMismatches` for a mismatch between the selected tab and the displayed panel. The probe needs one selected tab, one displayed panel, and distinct in-scope panels linked by `aria-controls` or reverse `aria-labelledby`. Ambiguous selection, links, or visibility produce `unverified` with a reason. Verify the rendered selection and repeat the activation step using the authorized interface.
- Read `reviewSignals.impossibleCalendarDates` for impossible Gregorian dates in recognized English calendar tables and grids. Calendar labels, weekday headers, or explicit date cells establish the calendar context. The probe requires a month and year from a label, caption, or preceding heading. It checks day cells against a matching English `aria-label`, ISO `time[datetime]`, or a contiguous day sequence starting at 1. Leading and trailing cells can belong to adjacent months across year boundaries. Sparse or conflicting evidence produces `unverified` with a reason.

Both signals use positional selectors. Calendar findings include parsed date numbers and the supported day count. Check `truncated` and confirm the displayed state before reporting a finding. An empty signal list alone gives no coverage guarantee for custom widgets, unsupported locales, or inaccessible surfaces.

### Native states in offline fixtures

Use `--explore-states` during a [State Coverage Audit](states.md) when a trusted local HTML fixture represents an in-scope component. The flag accepts only a local `.html` or `.htm` file. It disables page JavaScript and child frames in the offline context. Run comparisons separately with `--primary-selector` and `--compare-with`.

```sh
node scripts/measure-web.cjs --sizes 320x640,1280x800 \
  --explore-states /path/to/trusted-fixture/index.html
```

Read `stateExploration` in each run. Disclosure traces sample geometry through expansion and collapse. Only the expanded step includes `scrollRegions`. Check `probeTruncated` on that step. The runner skips named disclosure groups.

Field traces sample focus, geometry, and native validity in eligible empty text and email inputs and textareas. The `invalid` and `corrected` steps label attempted synthetic samples. Read `validity.valid` and `empty` for the actual result, which can vary with constraints such as `pattern` or `maxlength`. Check the `restored` flag on the final step of each trace.

Each step after `initial` includes `geometryComparison` against `fromState`. It compares the viewport-relative rectangles of the same measurable DOM elements within the inspected scope, including nearby elements. The `changes` entries give before and after rectangles and signed position and size deltas in CSS pixels. A top-left displacement or a dimension change greater than `geometryTolerance` (0.5 CSS pixels) counts as a change. Compare `changedCount` with the length of `changes` to check the per-step report cap. Separate counts show when elements gained or lost measurable rectangles.

Use `scrollDelta` and inspect the rendered states when interpreting changes. Disclosure expansion can legitimately resize its container and move the content below it. A change is a geometry observation. Verify whether it disrupts a task under SCREEN-11 or BUTTON-01. These synchronous samples do not measure animation, visibility within clipping boundaries, or pointer reachability.

Use `inspected`, `skipped`, `truncated`, and `limitations` to qualify coverage. The runner inspects up to 500 elements or the smaller `--limit`, with up to 12 traces per run.

These samples support rendered UI checks within the fixture. Verify app validation, field input handling, submissions, recovery, and other UX transitions through the authorized running interface or an authorized app test environment.

### Scroll regions

Read `reviewSignals.scrollRegions` for internal regions with vertical overflow that allow scrolling. Each candidate includes `clientWidth`, `clientHeight`, and `contentHeight` in CSS pixels.

- **UX-10** — Use `scrollableAncestorSelector` to locate an enclosing internal scroll region. The document scroller is excluded. Verify independent scrolling, scroll handoff at both ends, and access to content and actions using the relevant inputs.
- **UX-11** — Compare the client box with the usable area after accounting for sticky bars and other overlapping controls. For a detected collection, compare `firstRecordHeight`, `typicalRecordHeight`, and `largestRecordHeight` with the client height. `noCompleteItemFits` is true if none of the detected records fits by height and false if at least one does. Check whether a representative record and its actions fit together at a normal scroll position. For prose or a region without a reliably detected collection, `recordCount` is zero and the record heights and fit result are null.
- **UX-12** — Compare the collapsed and expanded states at the same size. Recheck record fit, new overflow, and nested scrolling after layout settles. Observe the expansion itself to verify focus and access to controls.
- **UX-13** — Compare how much space records occupy and how much remains after headers and secondary controls. Recheck representative content at supported widths, constrained heights, and increased text sizes.
- **UX-14** — Use the geometry of the open detail to assess its reading and action space. Walk through entry and return to verify that decision context, reading position, and focus carry through as appropriate.

### Component geometry and content

- **SCREEN-02 and UX-06** — Read `reviewSignals.componentOverflow` for text or controls that extend more than 2 CSS pixels past a local component boundary. Each candidate groups evidence by component and axis. `largestExcess` gives the greatest extension in CSS pixels. `clipped` identifies CSS clipping on the boundary. The probe skips deliberate scroll containers and text with ellipsis or line clamping. Verify the visible consequence and access to affected actions. Use this signal together with the element-level flags and `pageOverflowX` to trace the cause once.
- **UX-11 and UX-13** — Read `sidebarRecordFit` on detected sidebar collections in `reviewSignals.scrollRegions`. `usableHeight` accounts for clipping ancestors and supported full-width sticky bars inside the region. The record span includes descendant controls that move with the record. Compare `typicalRecordAndActionsHeight` with `usableHeight`, and use `noCompleteRecordAndActionsFit` to check whether even the shortest detected record fails. Verify a representative record and its actions at a normal scroll position.
- **SCREEN-13** — Read `reviewSignals.buttonSizeOutliers` for a button whose width or height differs from a consistent majority of comparable, enabled sibling buttons sharing a row. The minimum difference is the greater of 4 CSS pixels or 12% of the reference dimension. With variable label widths, the width check also compares the space outside the label and icon. Use the peer selectors to verify button roles, sizing variants, and label fit.
- **SCREEN-10** — Read `reviewSignals.iconTextAlignment` for a control with one supported icon beside a single line of text. The signed center offset is the icon's vertical center minus the text range's vertical center in CSS pixels. The minimum offset is the greater of 3 CSS pixels or 20% of the computed font size. Compare the glyph and label in the render to verify their perceived alignment.
- **SCREEN-07 and SLOP-14** — Read `reviewSignals.repeatedContent` for matching record text or a matching loaded image source in at least three sibling records. Image candidates use corresponding image order and a minimum rendered size of 32 CSS pixels on each axis. Output contains only the match kind, counts, and structural selectors. Verify which content repeats and whether it represents demo content, legitimate repeated data, or shared imagery.
- **UX-09 and SCREEN-12** — Read `reviewSignals.fixedBottomNavigation` for foreground overlap from fixed navigation that sits at the viewport's lower edge. `covered` samples text and controls under the layer at the current scroll position. `endOfScroll` projects the last measured task content to its supported scroll limit. Use the model as a cue and visit the endpoint to confirm coverage or blocked interaction.

- **FORM-02** — Read `reviewSignals.floatingLabelOverlap` for intersections between a rendered associated label and the estimated value text area of a populated single-line field. Confirm the actual overlap and the label's position with focus, after blur, and with autofill or a validation message where available.
- **SCREEN-02** — Read `reviewSignals.rowActionOverflow` for button geometry that extends horizontally past a detected list record or ARIA row. Intentional scrolling regions and overlays are outside this check. Confirm which actions are visible and usable at the relevant width and text scale.
- **GROUP-01 and MENU-01** — Read `reviewSignals.expandedMenuObstruction` for hit-test samples where a foreground element intercepts an action in a recognized open menu. Inspect the menu and the blocking layer in the current rendered state. Recheck keyboard focus, activation, and placement near edges in the running interface.
- **GALLERY-01** — Read `reviewSignals.carouselIndicatorMismatch` when a recognized carousel with explicitly linked slide indicators exposes a current selection that differs from the dominant visible slide. Wait for the carousel to settle before interpreting the sample. Check swipes and reversals in the running interface when geometry has no clear leading slide or the control uses custom markup.

Read `truncated` and check the scope before drawing conclusions. Each signal reports up to 25 candidates where applicable. The fixed navigation estimate assumes stable geometry and layer order. Verify virtualized lists, scrolling transitions, and keyboard focus in the running interface.

### Lists and banners

- **FEEDBACK-01** — Read `reviewSignals.bannerActionOverflow` for an action that extends beyond a recognized inline banner or clips against an internal boundary. Check which portion stays visible and reachable. Sample long messages and action labels before and after reflow and verify that any relocated action remains grouped with the message. The signal excludes intentional scrolling regions and out-of-flow overlays.
- **SCREEN-02** — Read `reviewSignals.listMarkerAlignment` for an offset between a rendered custom marker and wrapped list text. Inspect the marker relative to the first line and check the alignment of continuation lines. Compare list items at narrow widths and with enlarged text. Native and CSS-generated markers require rendered inspection when their boxes cannot be measured.

### Contrast across themes and hover

- **SCREEN-04 and SYSTEM-01** — Use `--scheme both` to sample `reviewSignals.themeContrastRegression` at the same viewport in light and dark contexts. Review equivalent text that meets its contrast threshold in one theme and falls below it in the other. Check the actual rendered themes, because a site may use its own theme setting. Verify focus, status indicators, and additional themes or states separately.
- **HOVER-01 and SCREEN-04** — Read `reviewSignals.siblingHoverContrastLoss` when running `--hover-selector` on a trusted local fixture. Inspect text in neighboring items that meets its contrast threshold before hover and falls below it during hover, including when a common container dims surrounding items. Confirm that required text and actions stay readable and usable across the whole interaction. Repeat for other relevant targets, themes, and keyboard focus states.

These contrast signals sample supported text on solid or compositable backgrounds and report structural selectors and ratios. Verify ambiguous pairs, gradients, images, and additional color pairs in the rendered view. Keep the component's role, state, size, and backdrop with each contrast result.

### State changes, overlays, and target stability

- **DIALOG-01** — Read `reviewSignals.sheetHeaderVisibility` when less than half of an identifiable title or close control remains visible above the content of a recognized open dialog or sheet after internal scrolling. Sample a populated view after internal scrolling. Inspect the pinned header, focus, and exit in the running interface.
- **PICKER-01** — Read `reviewSignals.selectedOptionVisibility` when less than half of an explicitly selected option is visible in a supported scrolling listbox or radio group. Check the list immediately after opening or reopening and look for a usable selection summary. Native select popups, unrendered options, and virtualized content require a separate check.
- **ONBOARD-01** — Read `reviewSignals.onboardingActionDrift` when `--primary-selector` and `--compare-with` compare a persistent entry action between two onboarding steps. Use the same control, viewport, theme, and relevant scroll position in both states. Compare the control's position and size and verify its identity, destination, and keyboard order separately.
- **SCREEN-04** — Read `reviewSignals.videoOverlayContrast` for low contrast in recognized text and simple text controls over a video that is already playing. The runner compares composited pixels at sampled playback times and keeps screenshot data in memory. Paused playback, uncertain geometry, and unsupported text treatments can leave the check unverified. Inspect poster frames, focus indicators, SVG icons, and other representative moments separately.
- **HOVER-01** — Read `reviewSignals.hoverTargetDrift` when `--hover-selector` opts into real pointer movement on a matching control in a trusted local fixture. Compare the painted hit area before and during hover. Check nearby targets and repeat from other approach directions as needed. This measurement samples real hover for about 600 milliseconds without clicking. Use a local HTML fixture and represent the interaction with CSS, as this mode disables JavaScript and blocks requests outside the fixture. Run it separately from `--compare-with`.

### Tooltip timing and motion

Use the browser runner for the sampled animation state. Run the interaction checks on a trusted local HTML fixture that represents the behavior in CSS. These options disable page JavaScript and block requests outside the fixture. Run them separately from state exploration and primary action comparisons.

```sh
node scripts/measure-web.cjs --tooltip-trigger '#help' /path/to/tooltip.html
node scripts/measure-web.cjs --motion-check /path/to/motion.html
```

- **TOOLTIP-01** — Read `reviewSignals.tooltipTiming` for the interval between sampled hover onset and a tooltip becoming visible. The trigger must be visible and point to one `role="tooltip"` with `aria-describedby`. The runner moves the pointer to the trigger without clicking. `hoverOnsetWindowMs` brackets appearance using the most recent hidden sample and the first visible sample. Chromium hit-tests the center of the tooltip’s in-viewport bounds, including elements with `pointer-events: none`. Clipping or overlap at that point can leave visibility unverified. The interval includes input and probe latency. The result is unverified if the probe cannot confirm exposure within about 1.25 seconds. Check whether brief pointer travel opens the tip and whether sustained hover leaves time to read. Exercise keyboard focus, movement onto the tooltip, Escape, and touch in the actual interface.
- **SCREEN-08 / SLOP-12** — Read `reviewSignals.scrollDrivenAnimation` for animations linked to a CSS Scroll or View Timeline in the sampled viewport. Each sample reports its timeline type, axis, progress when available, play state, and detected changes to geometric properties or opacity. An empty sample list means no supported timeline was observed. Check the entry, exit, and reverse directions at normal and fast scroll speeds. Verify access to information and controls during motion. Scroll-linked script effects and unsampled regions need live inspection.
- **SCREEN-08** — Read `reviewSignals.reducedMotion` to compare active geometric motion with the CSS motion preference switched to reduce. The candidate baseline includes geometric scroll effects, looping geometric animation, and time-based geometric motion lasting at least 100 milliseconds including positive delay. Each result gives the original sample and any active geometric motion on the same positional target, even if the animated properties change. `motion-persists` and `shortened` describe the observed motion. `no-matching-active-motion-observed` describes what the reduced snapshot could detect. Content that becomes static, hidden, or unavailable can all yield that observation. Verify equivalent information, feedback, and controls in the rendered state and exercise interactions separately. Script-driven effects require a live reduced-motion check.

### Responsive cards, dialogs, and carousel controls

- **AVATAR-01** — Read `reviewSignals.avatarTextProportion` for avatar sizes that differ substantially from the height of a nearby one- or two-line text block in a recognized avatar row. Check the actual image, name, and metadata together. Confirm the intended role and compare equivalent rows with enlarged text.
- **DIALOG-01** — Read `reviewSignals.modalHeaderCollision` when a recognized open dialog title intersects the hit area of its close control. Check the actual title and exit at narrow sizes, in longer locales, and with enlarged text. A deliberately separate header row can preserve space for both.
- **SYSTEM-03 and SCREEN-02** — Read `reviewSignals.fixedSizeContentOverflow` when clipping coincides with an explicit dimension or maximum on the affected axis. Confirm which constraint causes the clipping and whether growth or reflow restores access. Consolidate this finding with general component overflow evidence.
- **SYSTEM-03** — Read `reviewSignals.cornerActionDrift` when a run finds a media-card action at different offsets from its image frame between adjacent sampled viewport widths in the same scheme. Compare the action’s insets and reachability at each size. Check whether a layout change intentionally relocates the action. Single-width samples cannot establish drift.
- **GALLERY-01 and SCREEN-04** — Read `reviewSignals.carouselControlContrast` for a suspected contrast failure in a visible control of a carousel explicitly marked with `aria-roledescription="carousel"`. The browser runner samples clipped rendered pixels with and without the recognized text or glyph. It tests controls in the current rendered state without advancing the carousel or exporting images. The output contains ratio estimates, applicable thresholds, and structural selectors. Ambiguous samples can be unverified. Confirm the control and its focus and selection states over representative media crops, slides, and themes.

### Visual roles and compact navigation

- **SCREEN-10** — Read `reviewSignals.iconToLineHeightMismatch` for large differences between the rendered icon height and the adjacent single-line label’s line height in supported controls. Compare the visible glyph, its slot, the text scale, and the role in the render. This measurement separates size from vertical alignment, which `reviewSignals.iconTextAlignment` reports.
- **SCREEN-10** — Read `reviewSignals.svgIconOccupancy` for a small or off-center ink box inside a 12–48 CSS pixel inline SVG slot in a visible control. The probe flags an ink box below 65% of both slot axes or a center offset above 12% on either axis. It approximates the ink from basic vector shape bounds and stroke width. Curves, stroke joins, and angled shapes can affect that estimate. SVG reuse, masks, filters, image and font icons, and complex paint require visual checks. Compare optical weight and alignment with nearby controls at the same scale.
- **SYSTEM-01** — Read `reviewSignals.nearDuplicateColors` for distinct but perceptually similar opaque sRGB foreground, fill, or uniform solid border colors on comparable visible siblings. The report gives both RGB triples, their OKLab distance up to 0.02, sample counts, and example selectors. Compare the intended roles, state differences, backdrop, and design tokens in each supported theme. Report a duplicate after confirming that both values serve the same role.
- **COLOR-01 and SLOP-02** — Read `reviewSignals.accentColorOveruse` for a recurring chromatic accent that may give several visible elements similar emphasis. Check which elements actually compete with the primary action. Keep semantic, brand, and data colors where their roles warrant the emphasis.
- **NAV-02** — Read `reviewSignals.mobileMenuAlignment` for label-start outliers among comparable vertical navigation items at narrow sizes. Compare the rendered text edges, names, icon slots, and grouping. Preserve indentation that denotes a meaningful hierarchy and verify long labels and enlarged text manually.

### Anti-Slop surface candidates

The web probe collects these candidates automatically at each measured width and theme. Use the runner for entry states and rerun the read-only probe in the authorized browser after revealing a selected or other task-relevant state. Inspect `inspected` and `truncated` before interpreting the results.

- **SLOP-16** — Read `reviewSignals.repeatedDividers` for sibling dividers and single horizontal borders that appear to be painted. Inspect the group boundary and its rows to see whether the rules mark meaningful divisions or compete with the content.
- **SLOP-17** — Read `reviewSignals.repeatedFrames` for sibling surfaces with a painted border on all four sides. Check whether the frames help identify separate objects or break the reading order within one group.
- **SURFACE-01** — Read `reviewSignals.shadowDensity` for three or more qualifying outer box-shadow layers on one surface. It also finds the same layers on three or more siblings of the same kind covering at least 60% of comparable visible siblings. The output gives layer offsets, blur, and spread in CSS pixels with RGBA color. Inspect whether the elevation helps distinguish meaningful layers and whether repeated shadows compete with the task. Check inset treatment, focus indicators, drop shadows, and unsupported shadow colors in the render.
- **SLOP-18** — Read `reviewSignals.redundantSeparation` for a four-sided border accompanied by a distinct fill or an outer shadow. Check what each cue communicates in the rendered state. `borderSideCount`, `fillDelta`, and `shadowCount` describe the detected cues. `fillDelta` estimates the difference between colors.
- **SLOP-17 and SLOP-18** — Read `reviewSignals.accentEdges` for narrow colored edges on ARIA-selected or current elements, pressed buttons with a comparable unpressed sibling, articles, elements with the `alert` role, and elements with a `card` or `alert` class token. Each candidate gives the source, side, and thickness in CSS pixels. Supported sources include a distinct border, a sharp single-axis inset shadow, and a narrow painted pseudo-element anchored near an edge. The probe skips focused subtrees and forced colors for this signal. Confirm the cue, other indicators such as icons, and the state changes in the render. Preserve meaningful status, selection, and focus cues.
- **SLOP-17 / CARD-02** — Inspect `reviewSignals.nestedFrames` for closely nested painted frames, including pairs separated by one layout wrapper. Each candidate reports selectors for the outer and inner surfaces with their insets. Check whether the frames explain grouping or compete with the content.
- **SLOP-18 / SURFACE-01** — Inspect `reviewSignals.redundantSelection` for items with explicit selected, current, or pressed semantics that differ from a comparable peer in multiple painted cues. Visible fills, frames, narrow accent edges, and small decorative indicators can contribute. Indicator detection supports direct children with `aria-hidden="true"` that are checkmarks or have `data-selection-indicator`. Review the reported cues and comparison selector in the actual interface. Check which cues express persistent selection, keyboard focus, or another distinct state. Preserve combinations needed for accessible selection.

The repeated groups include a parent selector, a count of at least three matching siblings, and selectors for the first three. Confirm the appearance against the actual background and in each relevant state. Styled dividers, frames, and shadows can support grouping, selection, focus, or navigation. Report a finding only when the rendered evidence shows a concrete effect on the task or reading order.

The signals use structural selectors and numeric measurements. An empty array means the probe produced no candidate within its scope and supported cases. Inspect custom treatments and verify focus directly. Record coverage in the [final Anti-Slop review](anti-slop.md#final-review-for-create-and-improve).

### Primary action position

For BUTTON-01, compare the position of one primary action across rendered states with `--primary-selector` and `--compare-with`. Use a selector that matches one visible target in each document. The target can lie outside `--selector`. The first document receives the full report. The second supplies the comparison sample.

```sh
node scripts/measure-web.cjs --sizes 320x640,1280x800 \
  --primary-selector 'button[type="submit"]' \
  --compare-with /path/to/after.html /path/to/before.html
```

Read `primaryActionComparison` on each run. The runner compares viewport-relative top-left positions at matching viewport and scroll geometry. A distance greater than 2 CSS pixels reports `shifted`. Examine both rectangles and the measured displacement to determine whether the movement disrupts the task. If the comparison is `unverified`, check its reason or the reason on the affected sample. The comparison samples settled states. Observe the live transition to verify focus, timing, and whether the action stays usable during an update.

Read `reviewSignals.buttonNeighborShift` for movement of measured siblings across the same comparison. To check a transforming button's layout slot, set `--primary-selector` to a stable selector whose matched element and nearby sibling structure correspond across both fixtures. Sample a default and a settled pending, confirmed, or failed state. Compare at matching viewport and scroll positions. Check whether each displacement is expected reflow or changes the location of a nearby target during use. This comparison uses settled rectangles. Inspect the live transition and interruption handling separately.

## Native macOS window

Use [the macOS runner](../scripts/measure-macos.swift) to read geometry from the Accessibility (AX) tree of an authorized running app. Run from the skill directory on a local macOS desktop with Swift, the macOS SDK, and Accessibility access for the host that runs Swift. If the tools or access are unavailable, inspect the visible interface or an authorized screenshot and state which checks remain unverified.

```sh
swift scripts/measure-macos.swift --help
swift scripts/measure-macos.swift --pid "$test_pid" --list-windows
swift scripts/measure-macos.swift --pid "$test_pid" --window "$window_index"
```

Identify the test process and set `test_pid` to its verified PID. You can use `--bundle-id` with an exact, unique running bundle identifier in place of `--pid`. Prefer the verified PID when test and regular instances share an identifier. Match the listed bounds to the visible test window in the intended state. Use its zero-based index for `window_index`. If the match is ambiguous, resolve it within the authorized session before measuring. List windows again after changes that can reorder them. The runner reads AX attributes without interacting with the app.

Use the window-relative `windowRect` for comparisons within a window and `screenRect` for placement on screen. Both use top-left coordinates in points. App layout rectangles may use a different origin or describe a different region. AppKit can expose an AX frame larger than the `NSView` frame, such as one extra point per edge. Compare the actual bounds for each control. Screenshot coordinates use backing pixels or scaled image pixels. Compare with AX only when the capture origin, crop, and scale are known and the screenshot shows the same window and state.

Check `coverage.truncated`, `missingFrames`, and `unreadableBranches` before reporting what the sample covers. Raise `--limit` if the element count caused truncation. Use `--role AXButton` to report only buttons while keeping the same traversal scope. For large reports, pipe the output to a bounded summary when `jq` is available.

```sh
jq '{window, coverage, flagged: ([.measurements[] | select(.flags | length > 0)
  | {path, role, windowRect, flags}] | .[:10])}'
```

Match measured roles and positions to visible controls. Hidden or offscreen nodes can be present, and inaccessible controls can be absent. SwiftUI can merge multiple views into one AX element. Verify visual gaps, alignment, wrapping, and clipping in the rendered window. Check actual hit areas and focus through authorized interactions.

Use peer gaps and edge offsets, overlap flags, and frame sizes as cues. Peer comparisons cover enabled controls in the same scroll area and surface whose frames fit within known bounds. Supply `--min-target` in points only when the applicable product or input criteria define a minimum. Repeat measurements after the window settles at each relevant size and state. Compare equivalent controls by role and visible position because AX paths can change between runs.

## iOS Simulator viewport

Use [the iOS runner](../scripts/measure-ios.py) on an explicitly authorized, booted simulator. Open the intended test state in the foreground. Run from the skill directory on macOS with Python 3, Xcode, and a trusted local AXe executable. The runner reads the foreground accessibility tree and verifies its process ID against the exact bundle identifier you provide. Use non-sensitive test data. AXe accessibility strings are processed transiently in memory. Save only the sanitized geometry report.

The runner looks for AXe in this order. It checks `--axe PATH`, then `DESIGNED_AXE`, then searches the shell path for `axe`. It can also use AXe bundled with a local XcodeBuildMCP installation. If XcodeBuildMCP was installed through `npx`, locate a cached binary with this command. Verify its package origin before passing its path explicitly.

```sh
find "$HOME/.npm/_npx" -path '*/node_modules/xcodebuildmcp/bundled/axe' -type f
```

Set `test_udid` to the authorized simulator UUID and `test_bundle` to the exact test app bundle identifier. Set `axe_path` to the verified executable path if using an explicit path.

```sh
python3 scripts/measure-ios.py --help
python3 scripts/measure-ios.py --udid "$test_udid" --bundle-id "$test_bundle" \
  --axe "$axe_path" --list-windows
python3 scripts/measure-ios.py --udid "$test_udid" --bundle-id "$test_bundle" \
  --axe "$axe_path" --window 0 --min-target 44 --role Button --limit 500
```

The runner exposes the foreground app's composite viewport as synthetic index `0`. Confirm its bounds against the visible test state. Omit `--role` to inspect all reported roles. Use `--min-target` only when the applicable criteria define a minimum in points. Check `coverage.truncated`, `missingFrames`, and `unreadableBranches` before reporting coverage. Raise `--limit` for a truncated sample when possible. When `jq` is available, pipe the JSON output to this filter for a bounded view.

```sh
jq '{surface, window, coverage, flagged: ([.measurements[] | select(.flags | length > 0)
  | {path, role, windowRect, flags}] | .[:10])}'
```

Use `windowRect` for comparisons relative to the composite viewport and `screenRect` for placement on screen. Coordinates start at the top left and use points. Compare against screenshot pixels only when you know the capture origin, crop, and scale. Confirm gaps, alignment, clipping, wrapping, safe areas, and keyboard occlusion in the rendered view.

SwiftUI can expose several views as one element. Offscreen nodes may appear, and some visible views may have no reported frame. Use target sizes, overlaps, and peer gaps as cues. Check `coverage.unknownHittability` and verify the effective hit area through authorized touch checks. Repeat the sample at the relevant scroll position, keyboard state, orientation, and Dynamic Type size after layout settles. Match elements by visible position and role because paths can change.

If simulator measurement is unavailable or the issue requires a physical device, inspect the authorized device or a supplied screenshot. State which geometry or interaction checks remain unverified.

## Screenshot

Use [the image tool](../scripts/measure-image.py) for visible colors and geometry in supplied screenshots. It needs Python 3 and Pillow.

```sh
python3 scripts/measure-image.py --help
python3 scripts/measure-image.py /path/to/screenshot.png --scale 2 \
  --contrast 48,56,60,56 --box 40,48,140,48 --box 196,48,140,48 --row 50
```

Coordinates start at the top-left and use image pixels. Set `--scale` only when the image pixels per layout unit are known. With a scale of 2, an 80 image pixel width maps to 40 layout units. Keep units in image pixels when the scale is unknown. The JSON gives color samples and ratios, box dimensions, signed gaps and edge offsets for adjacent requested boxes, and pixel runs along requested rows or columns. A negative signed gap means the boxes overlap along that axis. Use solid foreground and background pixels for contrast. Check sample alpha, anti-aliasing, color profile, and any scaling or compression that could affect the result.

Screenshots support visible spacing, alignment, and color comparisons. Use the live interface to verify effective hit areas, layout behind the crop, focus behavior, or other states.

## Report and recheck

Use thresholds and flags to find candidates. Confirm each issue against the relevant rule, the rendered state, and its user impact. Include the location, viewport or image scale, state, measured value, unit, and comparison beside the finding. State uncertainty when the measurement depends on incomplete coverage, a fallback font, or approximate geometry.

For rechecks, use the same scope, dimensions, theme, state, and units as the original finding. Compare the before and after values when both are available. Attach corroborating measurements to the existing finding and report each distinct issue once.

## Responsive layout candidates

These web signals describe the current viewport and scroll state. Each signal returns at most 25 candidates with positional selectors. Run the probe at supported widths and inspect each candidate in its task context.

- **SCREEN-03** — Read `reviewSignals.truncatedText` for horizontal text with measured clipping from ellipsis or line clamping. `excess` gives the overflow in CSS pixels. `lineLimit` gives the configured line count for a clamp. The probe checks for a matching full title, tooltip, or disclosure in the nearby markup. Exercise hover, focus, touch, and the associated detail view as applicable. Confirm whether users can read the full value.
- **NAV-01 and SCREEN-12** — Read `reviewSignals.topHeaderObstruction` for text or controls behind a painted fixed or sticky top header. `covered` samples the overlap height in CSS pixels and identifies the currently focused target when covered. The probe checks the initial view of each scroll region and looks at focused targets and fragment destinations in scrolled views. Exercise actual scroll and focus transitions to verify when the obstruction occurs.
- **MAP-01** — Read `reviewSignals.mapMarkerOverlap` for pairs of small marker elements on recognizable DOM maps. A candidate requires more than 2 CSS pixels of overlap on both axes and at least 20% overlap of the smaller visible rectangle. The probe compares the first 50 eligible markers per map and skips explicit clusters. Check the marker shapes, labels, pan and zoom states, and whether users can identify and activate each place. Canvas, embedded documents, and other markers without a supported DOM representation require visual checks.
- **SCREEN-02 and SYSTEM-03** — Read `reviewSignals.cardDimensionOutliers` for cards whose widths or heights differ from at least two comparable peers. The probe compares complete rows in equal-track CSS grids. It skips explicit spans and short rows. `size`, `peerWidth`, and `peerHeight` use CSS pixels. A null peer dimension means that dimension did not meet the criteria for an outlier. Check content and layout intent at each relevant breakpoint before changing an individual card or shared sizing rule.
- **DATE-01** — Read `reviewSignals.calendarHeaderVisibility` in a scrolled date grid to check whether weekday context is available while day rows are visible. The probe samples the current scroll position. Inspect the calendar at representative positions, including a month boundary. Check that weekday labels and dates remain aligned, chosen endpoints are available, and pinned headers leave focus and dates visible.
