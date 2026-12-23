# Before and after

Each pair uses the same fictional data and the same viewport on both sides. The first three examples are static design studies. The [project search](#project-search) example includes two working pages you can test offline.

## Boarding pass

**What gate should I walk to?** A gate change can be easy to miss even when the new number is technically on the screen.

![Boarding pass before and after a gate change, with the new gate emphasized on the right](boarding.png)

**UX** · The original pass lists D12 between boarding time and group number. A passenger heading for D8 could easily miss the update at the bottom. Put the previous gate beside the current one and keep boarding time in the same row.

**UI** · Make D12 the largest value in the details section. Mark D8 as the previous gate. Pair color with an explicit change label so the update survives a grayscale display.

**Check** · Cover the left side and ask someone to name the gate and boarding time. Check that the aircraft follows the route at the size readers see. Then try the same task with an unchanged gate and an unassigned gate in the product.

[View the layout source](boarding.html) · [SCREEN-01 and SCREEN-04](../designed/references/screen.md)

## Upload queue

**Which files need my attention?** A batch can finish even when some files fail. Its status should show what remains to be done.

![Upload queue before and after, replacing a cramped error log with file-level recovery](queue.png)

**UX** · A lost connection and an unsupported file need different remedies. Reconnect and retry `ridgeline.mov`. Replace `tidepool.avi` with an MP4 or MOV. Leave the successful upload alone.

**UI** · The original queue hides the third file behind a scrollbar while the lower half of the panel sits empty. Once the batch finishes, show the final counts in place of the progress meter. Group each failure reason and its action with the affected filename. The thumbnails and spacing already separate the rows.

**Check** · In a test build, expand a long error at the smallest supported height. Check that a complete failure and its action fit together. Retry one file and verify the successful uploads remain untouched.

[View the layout source](queue.html) · [UX-11](../designed/references/ux.md) · [UPLOAD-02](../designed/references/workflows.md#upload-02--recover-one-transfer-at-a-time) · [LOAD-03](../designed/references/rules.md#load-03--trustworthy-progress)

### While uploads are active

![Upload queue before and after, showing one uploaded file, one queued file and 156 of 248 MB transferred for the current file](queue-active.png)

Earlier in the same batch, `daybreak.mp4` has uploaded, `ridgeline.mov` has transferred 156 of 248 MB, and `tidepool.avi` is queued. The revised queue shows the file count and labels the current transfer in megabytes. When the batch finishes, the final counts and recovery actions take over.

[Open the active layout](queue.html?state=active) · [Open the finished layout](queue.html)

## Cash flow

**How much did I keep this month?** The original dashboard gives income, spending and net cash flow equal weight. The comparison with May sits below the chart.

![Finance dashboard before and after, grouping net cash flow, monthly change and trend](cashflow.png)

**UX** · Lead with June’s net cash flow of $4,280. Show May’s $3,640 alongside the $640 increase (17.6%). Keep income and spending together so the reader can check the arithmetic.

**UI** · Keep the existing typeface. Use size and spacing to distinguish the total from its breakdown. Connect the eight observations with straight segments on a labeled dollar scale so the reader can see each dip.

**Check** · Subtract $8,360 in spending from $12,640 in income. The result should match both the headline and the end of the chart. Divide the $640 increase by May’s $3,640 to verify the rounded percentage. In a working dashboard, change the date range and verify every figure follows it.

[View the layout source](cashflow.html) · [DASH-02, DASH-03 and DASH-08](../designed/references/rules.md)

## Project search

Open [before.html](before.html) and [after.html](after.html) locally in a browser. Both pages use one fictional project, Atlas. Its status is Active. Both pages start with Archived selected. The examples work offline and reset on reload.

| Before · Hidden filter | After · Visible filter |
| --- | --- |
| ![Atlas search with zero projects and no visible active filter](before.png) | ![Atlas search with a removable Archived filter, an explanation and a Show Atlas button](after.png) |
| **One click on Filters** opens the menu. | **One click on Show Atlas** reveals Atlas. |
| ![Status menu open with Archived selected](before-step.png) | ![One result with the Atlas project marked Active](after-step.png) |

## Reproduce the audit

> Use Designed to audit the search for Atlas. Explain the empty state, test how to recover with the keyboard and measure message contrast. Keep the layout. Report only.

### UX findings

**1. Medium · The filter hides the only match** · [SEARCH-01](../designed/references/rules.md)

The screen says “No results” and the filter button says “Filters”. To find Atlas, users must open the menu, discover the active restriction and select “All statuses”. The restriction persists as they edit the query. The project is recoverable, but the initial message gives no reason to suspect a filter.

Show a removable “Archived” filter beneath the search field. Explain why it hides Atlas and offer “Show Atlas” when removing Archived would reveal a match for the entered query. Keep the query when either action removes the filter.

### UI findings

Keep the compact search panel, visible field label and aligned controls. Local polish is enough because the layout already groups the query with the filter.

**2. Medium · The recovery message is hard to read** · [SCREEN-04](../designed/references/screen.md)

The only explanation in the empty state uses 14 px text in `#999999` on white. Its contrast ratio is 2.85:1. That falls below the 4.5:1 target for normal text and can hide the explanation at every failed search. Use `#475569` and remeasure on the same white background.

### Verification

| Finding | Result on the revised example |
| --- | --- |
| 1 | **Fixed.** Tab to “Show Atlas” and press Enter. Atlas appears with its Active status, the query stays intact and focus returns to Filters. Open Filters and select Archived to reproduce the empty state. The “Remove Archived filter” button also reveals Atlas in this state. |
| 2 | **Fixed.** The explanation uses 14 px text with 7.58:1 contrast against white. |

Change the query to “Orion” or leave it blank. Check that “Show Atlas” disappears. Open Filters and press Escape to check that the menu closes and focus returns to Filters.

The example covers local filtering and keyboard recovery. Server errors, touch devices and screen reader output remain unverified.
