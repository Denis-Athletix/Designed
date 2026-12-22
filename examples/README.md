# Finding a project hidden by a filter

Open [before.html](before.html) and [after.html](after.html) locally in a browser. Both pages use one fictional project, Atlas. Its status is Active. Both pages start with Archived selected. The examples work offline and reset on reload.

| Before | After |
| --- | --- |
| ![No results with the status hidden](before.png) | ![Archived status and a Clear filters button](after.png) |

## Reproduce the audit

> Use Designed to audit the search for Atlas. Explain the empty state, test how to recover with the keyboard and measure message contrast. Keep the layout. Report only.

### UX findings

**1. Medium · The filter hides the only match** · [SEARCH-01](../designed/references/rules.md)

The screen says “No results” and the filter button says “Filters”. To find Atlas, users must open the menu, discover the active restriction and select “All statuses”. The restriction persists as they edit the query. The project is recoverable, but the initial message gives no reason to suspect a filter.

Show “Archived” on the control, name the search scope in the message and offer “Clear filters”. Keep the query. Verify that the action shows the active project, returns focus to the filter control and leaves “Atlas” in the input.

### UI findings

Keep the compact search panel, visible field label and aligned controls. Local polish is enough because the layout already groups the query with the filter.

**2. Medium · The recovery message is hard to read** · [SCREEN-04](../designed/references/screen.md)

The only explanation in the empty state uses 14 px text in `#999999` on white. Its contrast ratio is 2.85:1. That falls below the 4.5:1 target for normal text and can hide the explanation at every failed search. Use `#475569` and remeasure on the same white background.

### Verification

| Finding | Result on the revised example |
| --- | --- |
| 1 | **Fixed.** Tab to “Clear filters” and press Enter. Atlas appears with its Active status, the query stays intact and focus returns to the filter. Select Archived again to reproduce the empty state. |
| 2 | **Fixed.** The rendered message now has 7.58:1 contrast at the same font size. |

Tested in Chromium at 320, 390 and 1280 CSS pixels wide. The images show the top of the 390 px view. The example covers local filtering and keyboard recovery. Server errors, touch devices and screen reader output remain unverified.
