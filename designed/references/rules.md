# Interface rules

Use **When** to choose a rule. Identify the concrete problem under **Avoid**, propose the correction under **Do**, and apply **Verify** to the resulting design. Adapt optional treatments to the product's components, design tokens, viewports, and English locale. Use [Commerce](commerce.md) for product grids, shopping carts, and checkout.

## Pricing section

### PRICE-01 — Plan cards and detailed comparison

- **When** — Users need to compare prices and key differences across plans.
- **Avoid** — Long feature lists that bury the price, billing period, or main differences.
- **Do** — Lead with the price and billing period. Keep the plan purpose, key differences, and material terms in each card. Group the remaining features in a detailed comparison table.
- **Verify** — Compare plans at narrow and wide viewports. Confirm that readers can find a feature and identify which plans include it.

### PRICE-02 — Billing periods and savings

- **When** — A plan offers monthly and annual billing or displays annual savings.
- **Avoid** — Showing a discounted monthly equivalent by itself, leaving stale prices after a period change, or crossing out an unsupported comparison price.
- **Do** — Display the selected period, the actual charge, and any verified savings together. Label monthly equivalents and annual charges separately. For example, use “$10 per month, billed at $120 per year” for a plan with those terms. Update all billing labels and amounts together.
- **Verify** — Switch periods in both directions. Check currency, period, amounts, and savings against the plan terms. For a 12-payment monthly baseline, subtract the annual charge from 12 monthly payments.

### PRICE-03 — Plan emphasis and action labels

- **When** — Plan cards lead to different actions or emphasize a recommended plan.
- **Avoid** — Giving sign-up, trial, and sales contact buttons the same “Get started” label. Avoid badges that compete with the price and button, and claims the plan terms cannot support.
- **Do** — Label the next step, such as “Start for free,” “Start free trial,” or “Contact sales.” If the product recommends a plan, emphasize one plan, for example with an integrated label and border. Use “Most popular” only when usage data supports it. Check cancellation, trial, and payment-card claims against the plan terms.
- **Verify** — Match each label to its action or destination. Check the claims and make sure secondary actions remain visible.

## Individual pricing card

### CARD-01 — Plan name, terms, and action

- **When** — Users need to scan a plan's price, benefits, and next step in one card.
- **Avoid** — Giving the badge, name, price, details, and action equal visual weight or scattering related terms.
- **Do** — Group the name and badge at the top, price and benefits in the middle, and the cancellation note and action at the bottom. Consider an inset surface, contrast, or a soft shadow to emphasize the middle. A wide left-to-right card can place its primary action at the lower right when that fits the reading order.
- **Verify** — Check reading order, contrast, and wrapping at target widths and in supported themes. Confirm that the price and action stand out while secondary terms stay readable. Test the button's action.

## Sign-in

### SIGNIN-01 — Choice of sign-in method

- **When** — An entry screen offers multiple sign-in methods or a choice between sign-in and account creation.
- **Avoid** — Duplicating routes, showing provider icons without names, or burying a preferred method under the credential form.
- **Do** — Give each method one clear entry point. Put connected providers first if the product prioritizes provider sign-in. Keep registration clear. Consider “Sign in with email” to reveal the form if it suits the flow. Preserve password recovery, required legal links, and existing authentication settings.
  - **Shared entry** — Consider one entry screen when returning and new users start with the same email or provider choice. Carry the input to the right next step and show whether the user will sign in or create an account before commitment. Keep distinct paths where invitation, eligibility, provider constraints, or legal terms require them.
- **Verify** — Check each available method, registration, recovery, and access to legal information in a test environment. Test new and returning users through any shared entry. Check the action, retained input, and behavior when users back out or choose another method. If a button reveals the email form, test the reveal and resulting focus.

### SIGNIN-02 — Mobile placement

- **When** — Sign-in actions must stay reachable on small screens, with the keyboard open, or in a constrained dialog.
- **Avoid** — Oversized branding, decorative containers, or generic greetings that push actions out of view or under the keyboard.
- **Do** — Keep copy short and stack actions. Consider positioning the action group lower when it fits the viewport. Keep the brand, actions, and legal links readable. Respect safe areas and allow scrolling when space is tight. In a dialog, size from its content up to the available space. Let fields and errors reflow, and keep the submit, recovery, and dismissal controls reachable. Apply DIALOG-01 to focus and dismissal.
- **Verify** — On a small viewport, check the screen with the keyboard closed and open. Check the dialog at a short window height and with enlarged text. Reveal a credential error and verify that the error, affected field, and actions remain reachable. Verify scrolling and visible focus before and after dismissal.

## Age input

### AGE-01 — Readable value and precise selection

- **When** — Users need to see and adjust a whole-year age precisely.
- **Avoid** — A small or unlabeled readout, coarse movement between years, and drag-only controls.
- **Do** — Give the number and unit clear prominence. Use tabular numerals. If a ruler suits the range, consider a centered marker over a horizontal scale with year ticks, longer five-year ticks, and decade labels. Provide an accessible way to change the age without dragging.
- **Verify** — Check adjacent years, both bounds, and agreement between the marker and readout. Check “1 year old” and “21 years old” if the range includes them.

### AGE-02 — Snapping after a drag

- **When** — A draggable ruler selects a whole-year age.
- **Avoid** — Resting between ticks, drifting past the bounds, or sending a value different from the readout.
- **Do** — On release, snap to the nearest allowed whole year. For equally spaced ticks, use `x = centerX + (tickAge - currentAge) × step`, where `step` is the spacing between annual ticks. With a fixed marker, dragging the scale left increases the age. Treat inertia, blur, and sound as optional enhancements for approval.
- **Verify** — Drag slowly and quickly in both directions. Compare the resting marker, readout, and submitted age. Test keyboard input and reduced motion.

## SMS verification code entry

### OTP-01 — Field states and recovery

- **When** — Users need to enter an SMS code or recover from a failed or expired attempt.
- **Avoid** — Hiding where the code was sent, rendering all field states alike, or conveying errors only with color.
- **Do** — Use a brief heading such as “Enter the code.” Show the destination according to the product's privacy rules. Match digit slots to the configured length. Distinguish empty, focused, filled, and invalid states. Show text errors, keep “Resend code” available when allowed, and display wait or expiry information when reliable.
- **Verify** — Inspect empty, partially filled, invalid, and expired states. Check focus visibility, error text, and when resend becomes available.

### OTP-02 — Entry, paste, and submission

- **When** — Users type, paste, or autofill a one-time SMS code.
- **Avoid** — Single-digit-only paste, forced re-entry to correct one digit, and duplicate submissions.
- **Do** — Support full-code paste and use platform SMS autofill where available. If fields are separate, advance on entry and allow earlier digits to be edited. Consider automatic submission if it fits the existing flow. Submit one complete value per attempt and allow edits after failure. Preserve verification and retry controls. Accept common grouping separators in pasted codes. Preserve leading zeros and allow a user to replace any digit. With separate fields, make Backspace from an empty slot reach the previous slot.
- **Verify** — Test typing, paste, deletion, and correction. Check supported autofill and manual entry without it. Test successful and failed submissions in a test environment and reduced motion for any input animation. Paste a grouped code beginning with zero. Backspace from an empty middle slot, correct a digit, and check the value that will be verified.

## Dashboard metrics

Start every dashboard review with the opening view and scope checks in DASH-01. Follow the reader's question through change (DASH-02), history (DASH-03), goals (DASH-04), thresholds (DASH-05), or composition (DASH-06). Apply DASH-07 to the underlying calculations, DASH-08 to charts and tables, and DASH-09 to cash and debt. Include only views supported by the data and the decision. Mark calculations unverified when only a screenshot is available.

### DASH-01 — Current total

- **When** — Users need a current total to make a decision or decide what to investigate.
- **Avoid** — Giving every metric equal prominence, calling stale data “Right now,” or requiring a filter change to answer the main question.
- **Do** — Identify the audience, decision, and next useful investigation. Lead with the answer and its population and period. Reserve headline cards for key measures. Put related comparisons together and open supporting records from the relevant view. Place filters at the scope they affect. Show the snapshot's “As of” date or time, and make stale data apparent.
- **Verify** — Confirm the opening view answers the main question and makes the next investigation available. Change filters and reconcile the active population across cards, plots, drill-downs, and exports. Check that “All” clears its restriction and that zero, unavailable data, and stale data are distinguishable.

### DASH-02 — Comparison with a baseline

- **When** — Users ask what changed compared with an earlier period, cohort, or benchmark.
- **Avoid** — A bare arrow or percentage, unequal coverage, or comparisons between cohorts with different observation ages.
- **Do** — Show the current and baseline values together with meaningful labels and date ranges for period comparisons. Align definitions, units, windows, and coverage. Label differences as counts, percentages, or percentage points. Use color for better or worse only when the objective makes that meaning clear. Use DASH-08 for comparison charts.
- **Verify** — Recalculate the change from unrounded values within the stated scope. Check the sign and unit. Confirm that both values and their periods remain available without switching filters. Mark relative change unavailable when the baseline is missing or zero.

### DASH-03 — Trend over time

- **When** — Users need to see how a measure changes over time.
- **Avoid** — Replacing a history with one delta, filling gaps with zeros, or smoothing in ways that imply unobserved values.
- **Do** — Plot observations in time order and label the interval and window. Show missing observations as gaps and mark incomplete periods. Use a sparkline only when its history adds context to the headline metric. Align its period with the metric or label the difference.
- **Verify** — Compare endpoints and intermediate points with source timestamps, intervals, and values. Check that missing observations, partial periods, and true zeros remain distinguishable.

### DASH-04 — Progress toward a goal

- **When** — Users need to see how much of a time-bound goal is complete.
- **Avoid** — A percentage without a target or period, or an “On track” claim based solely on completion so far.
- **Do** — Show the achieved value, target, share reached, and goal period. Include time remaining when known. Keep observed results, targets, and modeled outcomes distinct. Use “On track” only when a defined pace or forecast supports it.
- **Verify** — Recalculate progress from unrounded values for the same goal period. Check the deadline and any forecast assumptions. Test missing, reached, and exceeded targets.

### DASH-05 — Threshold status

- **When** — Users need to know whether a measure meets a required level.
- **Avoid** — Hiding the numeric requirement or relying on color alone to convey status.
- **Do** — Show the actual value, requirement, and a text status such as “Below target.” When a chart helps, place the value and threshold on the same scale.
- **Verify** — Test values above, at, and below the requirement against its comparison rule. Confirm the units, marker, and status agree.

### DASH-06 — Status mix

- **When** — Users need to understand how records are distributed across statuses.
- **Avoid** — Unlabeled segments or a part-to-whole chart for overlapping groups.
- **Do** — Show the scoped total and label each status with a count or share. Consider a segmented bar when mutually exclusive statuses make up a whole. Use aligned bars when comparing individual quantities matters.
- **Verify** — Reconcile the parts against the same filtered total and check unknown statuses, rounding, and empty populations. Confirm the labels identify all parts without color.

### DASH-07 — Definitions for unfamiliar metrics

- **When** — A calculation, abbreviation, or data limitation affects how users interpret a measure.
- **Avoid** — Hover-only definitions, hidden denominators, or combining subgroup metrics that cannot be added.
- **Do** — Explain an unfamiliar measure at first use. State the counted unit, included population, and denominator where relevant. Keep material uncertainty visible near the value and make source and method details accessible. Aggregate at the correct grain. Recompute rates from their numerators and denominators, and recount distinct records across overlapping groups.
- **Verify** — Check the definition, source, and calculation against the active scope, including nulls and incomplete coverage. Open and dismiss any definition control with keyboard and touch, and check hover where supported.

### DASH-08 — Chart scales, series, and exact values

- **When** — Users need visual comparison, precise lookup, or records to investigate and act on.
- **Avoid** — Duplicate summaries, truncated quantity bars, incompatible comparison scales, or exact values available only on hover.
- **Do** — Use lines for trends and aligned bars for category comparisons. Use tables for identifying records, comparing exact values across fields, and taking action. Give each view a distinct job. Label series, units, and intervals. When marks distinguish multiple material categories, identify them through direct labels or a legible legend tied to the marks. Check whether users can decode the chart before considering optional drill-downs or refinements. Start quantity bars at zero and use consistent scales for direct comparisons. Make narrowed line-chart bounds clear. Identify series with labels, shapes, or line patterns in addition to color. Provide exact values through readable labels, accessible details, or a table. Label series next to their marks when labels can fit. For a notable change, consider an annotation tied to a documented event and distinguish the event from an explanation of the change.
  - **Period comparisons** — Show both periods on a shared scale when users need to compare their trends. Align equivalent points, such as day of week, only when the comparison justifies it. If a chart uses a point guide, show both values and their actual dates together at the selected point. Keep the guide within its data bounds and provide an equivalent way to inspect those values by keyboard and touch.
- **Verify** — Match plotted positions and exact values to source data. Spot-check zero, negative values, outliers, and tick spacing where relevant. Check that interpolation preserves observed peaks and dips. Inspect the rendered chart at its narrowest supported width. Check that a comparison guide aligns with the selected observations and that both actual dates and values are available. Keep labels clear of lines, markers, and other labels. Identify series without color and retrieve exact values with keyboard, touch, and a screen reader. Check direct labels and annotations at narrow widths and verify the annotation against its underlying date or event.

### DASH-09 — Distinguish available cash from debt

- **When** — A dashboard combines cash, account balances, credit, or amounts owed.
- **Avoid** — Presenting available credit as owned cash, relying on color to distinguish debt, or showing a single total whose meaning changes across accounts.
- **Do** — Label amounts by meaning, such as “Available cash,” “Credit available,” or “Amount owed.” Group assets and liabilities separately when users need to distinguish spending capacity from obligations. For a combined measure such as net position, label it and show what contributes to it. Give the relevant currency, scope, and date. Keep signs and accessible labels consistent with the chosen presentation.
- **Verify** — Compare a cash account, a debt balance, and an unused credit line against their underlying values. Check zero, negative, and unavailable values, including different currencies when supported. Confirm that readers can identify spendable cash and amounts owed without relying on hue or opening a detail view.

## Multi-record editing

### BULK-01 — Selection scope, count, and actions

- **When** — Users can edit records as a group or need to understand the scope of a selection before acting.
- **Avoid** — Forcing one-record-at-a-time edits where grouped editing is supported. Avoid putting a bulk action beside an ambiguous selection or count.
- **Do** — Provide labeled row selection controls and a count such as “3 transactions selected.” Let users see which records are selected before a consequential bulk action. When the selection spans pages or filters, provide a way to inspect the selected records by names or other distinguishing details. Offer “Edit selected” where supported and respect each record's edit permissions. Put eligible actions and “Clear selection” near the count. Give the header checkbox unchecked, mixed, and checked states for the current page. Activating a mixed header checkbox selects the remaining rows in that scope. If cross-page selection is available, make “Select all 247 matching records” a separate action and keep the count and selected IDs consistent when pages change.
- **Verify** — Select, deselect, and clear several rows. Compare the count and eligible action targets with the selected record IDs. Test page and filter changes where supported. Verify that users can identify off-page selections before acting. Select some rows, activate the mixed header checkbox, and select across pages if supported. Confirm filter changes never silently broaden the targets of a bulk action.

### BULK-02 — Independent row expansion

- **When** — A selectable table row can also show details.
- **Avoid** — Coupling expansion and selection to one control or clearing the selection when users open details.
- **Do** — Give “Show details” its own accessible control and expose its expanded state. Preserve selection as users expand and collapse rows.
- **Verify** — Open and close selected and unselected rows with pointer and keyboard. Check that selected IDs, checkboxes, and the counter stay consistent.

### BULK-03 — Context, drafts, and change counts

- **When** — Users edit and review fields across several selected records before saving.
- **Avoid** — Losing the record identity, dropping drafts when switching records, or counting repeated edits to a single field more than once.
- **Do** — Keep selected records identifiable. Consider a side panel that leaves the original table visible. Track separate drafts by record and mark changed fields in text. Distinguish “Edit 3 transactions” from “3 fields changed across 2 transactions.” Remove a field from the change count when its value returns to the original.
- **Verify** — Change two fields on one record and one on another, then switch between records. Change the same field again and restore its original value. Check drafts, field and record counts, and what save and cancel do.

### BULK-04 — Actionable field errors

- **When** — Validation fails for a field in a multi-record edit.
- **Avoid** — A generic error that omits the record, field, and correction. Avoid losing other pending edits after a failed attempt.
- **Do** — Identify the record and show the correction next to the field. Use “Enter a seat number such as 24A” if that matches the actual rule. Mark collapsed records with errors and make the affected field easy to reach. Preserve other drafts.
- **Verify** — Trigger a known validation error in a test environment. Use the keyboard to find the affected field, correct it, and retry. Check that other pending edits remain intact.

## Primary navigation

### NAV-01 — Header during browsing

- **When** — A fixed, sticky, or collapsible header takes space from content users scroll to read.
- **Avoid** — Covering content throughout browsing or making menu, search, and cart hard to reach once the header leaves view.
- **Do** — If browsing benefits from more space, consider compacting or hiding the header after purposeful downward scrolling. Restore it on upward scrolling or when its controls are needed. Keep it visible at the top, while it contains focus, and while its menu or search is open. Preserve the visible content anchor as header height changes. Keep essential actions accessible and account for header height when scrolling to a target. Support a stable or immediate presentation with reduced motion.
- **Verify** — Scroll in both directions, including short reversals near the collapse threshold. Check the same content anchor before and after each change. Look for flicker, layout jumps, and content or focus obscured by the header. Test direct navigation to a content anchor and access to header controls with touch and keyboard. Repeat with reduced motion.

### NAV-02 — Visible destinations and secondary menu

- **When** — Users frequently switch among a small set of primary destinations that are hard to find in a hidden menu.
- **Avoid** — Hiding every destination behind one icon or adding so many tabs that the labels and touch targets crowd each other.
- **Do** — Consider visible bottom tabs for the highest-priority destinations. Give each tab a short text label. Put less frequent destinations in a labeled menu if needed. Account for the safe area and leave space below scrollable content. Mark the current destination in the navigation wherever peers are visible. Use a persistent cue such as a marker, shape, or weight change. Expose the current state to assistive technology. In a secondary menu, group links under meaningful headings. Use a single reading column on narrow screens when parallel columns obscure which heading belongs to each link. On websites with a home destination, link the site identity to it where that convention fits. Give the link an understandable name and provide a clear route home if the logo and destination would be ambiguous.
  - **Wide navigation** — When there is room for readable labels and usable targets, expose frequent destinations directly in the header or sidebar. Group less-used links in overflow where needed. Choose the change point by the rendered space, labels, and platform pattern. Check direct access and the current destination just before and after it, including with zoom or enlarged text.
  - **Compact menu layout** — When columns make the reading order unclear or labels wrap unpredictably, use a single vertical sequence grouped by purpose. Align equivalent label starts within a group and indent only when it indicates a relationship such as nesting. Preserve localized labels, comfortable hit areas, and a stable open and close trigger where the same control can serve both states.
  - **Tab bar decoration** — Keep each destination label and selection cue legible over the content below. Check that floating surfaces, shadows, or moving accents leave sufficient space for destinations and do not cover the last item or action. Use platform conventions for placement.
  - **Prominent central action** — A larger central control can suit a frequent action such as creating a record. Distinguish the action from destination tabs. Give it a clear name and preserve space and separate touch targets for nearby tabs. Keep the active destination clear when the action opens and closes.
- **Verify** — Find representative primary and secondary destinations at the narrowest supported width. Check that the visible cue matches the displayed destination on direct entry and after navigation. Move focus or the pointer to another item and confirm the current destination remains clear. Check whether the bar covers content or actions. Open the secondary menu with long labels and enlarged text. Check group scanning, label alignment, reading and focus order, and return to the trigger after closing. If there is a central action, activate it and each adjacent tab. Dismiss or finish the action and check that the actual destination remains indicated. Open a populated secondary menu at a narrow width. Check that users can scan each section and reach its links in the visible reading order. From a deep page, find and activate the home route by touch and keyboard. Check that it leads to the intended site or workspace home.

## Sidebar navigation

### NAV-03 — Sidebar priority, search, and selection

- **When** — Persistent side navigation holds common destinations, secondary items, and optional search or a compact mode.
- **Avoid** — Hiding the current location when the sidebar collapses, giving every destination equal priority, or leaving essential items unreachable in a short window.
- **Do** — Keep high-priority destinations easy to reach and group secondary items by purpose. Apply NAV-02 to keep the current destination apparent in expanded and collapsed layouts. In compact mode, give icons accessible names and make full labels available by keyboard and touch. Keep descriptive text visible if users must distinguish unfamiliar or ambiguous destinations. Provide a visible search entry where search belongs in the sidebar and support keyboard focus and lookup. Allocate height so scrolling keeps destinations reachable without pinned controls hiding them. Use the platform selection pattern and compare both sidebar widths. If a stripe repeats a selected fill with no added meaning, use the cue that best preserves selection. Keep a distinct focus cue. Apply SCREEN-04 and SURFACE-01 for selection, SHORTCUT-01 for search shortcuts, and MOTION-02 for a morphing treatment.
- **Verify** — Select an item and collapse, expand, and shorten the window. Check that the active location stays clear and that all in-scope destinations remain reachable. Move focus to a different item and check that the current destination and focus remain distinguishable in both widths. Use keyboard search, select a result, dismiss it, and check the resulting navigation and focus.

## Footer navigation

### NAV-04 — Footer contact and next action

- **When** — Visitors reach the end of a page and may want contact details, support, or a route to continue.
- **Avoid** — Burying contact behind vague labels, placing a row of competing calls to action after the content, or letting an endless feed block access to a needed footer.
- **Do** — Group essential links by purpose with descriptive labels. Surface the available contact or support route where visitors expect it, including hours or channel details when they affect the choice. Offer one contextual next action when the preceding content leads to it. Give alternatives their appropriate hierarchy. Apply PAGE-01 when loading more content can block the footer.
- **Verify** — Reach the footer from a long page and find the contact route and any next action at narrow and wide sizes. Check visible labels, keyboard order, and destinations. Confirm that the available contact method and stated conditions match the route.

## Loading and response

### LOAD-01 — Placeholders for known content

- **When** — A content view has a predictable layout and can take long enough to leave a noticeable gap.
- **Avoid** — A blank view with no loading status, placeholders that move content, or hidden values while unrelated media loads.
- **Do** — Show known text and values as soon as they are available. Reserve space for unresolved content, including images. Match shapes to the layout, such as a circle for an avatar and lines of different lengths for headings and body text. If shimmer fits the product, consider a subtle sweep in the reading direction. Provide a static reduced-motion state and expose the loading status. If regions load independently, keep the shell and available controls usable, then replace each placeholder as its region resolves. Keep controls that depend on unresolved data pending until their prerequisites are ready and explain the wait where it affects the task. For a slow image, show a lightweight preview when available and keep its frame stable as the full image replaces it. Retain a usable fallback if the full image fails.
- **Verify** — Throttle the connection and compare the placeholder and loaded layouts at target widths. Check reduced motion and transitions to empty, error, and retry states. Delay or fail the images while text and values load. Check that known values are available before the images. Check that working regions stay usable, dependent controls wait for the right data, and late content cannot move an active control under a pointer or finger. Throttle and fail the full image request. Check that the frame and nearby controls stay stable and that any essential text remains available.

### LOAD-02 — Immediate action acknowledgment

- **When** — An action takes time to confirm, such as saving a preference or toggling a favorite.
- **Avoid** — Leaving the action visually unchanged while it is pending or showing a final success the system cannot confirm.
- **Do** — Acknowledge activation immediately. Show a pending state when confirmation matters. For a low-risk reversible action, consider updating the control and count optimistically. Reconcile the result with the server, and restore the previous state with a clear recovery message if the request fails. Prevent repeat submissions while one request is pending. If controls allow rapid reversible changes, ignore stale feedback and resolve pending state against the latest server-confirmed value.
- **Verify** — Test slow success, failure, and repeated activation. Check that the final control state and count match the confirmed result for each case. If rapid changes are supported, delay the first response until after the second and confirm the displayed state reflects the latest confirmed choice.

### LOAD-03 — Trustworthy progress

- **When** — An interface shows progress for work that takes a noticeable amount of time.
- **Avoid** — Inventing a percentage, showing a final result while work remains, or leaving progress visible after all items have reached an outcome.
- **Do** — Use measured work or steps when available. Otherwise, show an indeterminate state. If transitions in a measured indicator feel abrupt, consider easing each advance while keeping the reported progress accurate. Show the current stage if it helps users understand what remains. Display an estimated time only when it has a reliable basis. A countdown or elapsed timer communicates time. Where the task needs an indication of work done, include a supported stage or completed units. Use an indeterminate indicator if progress is unknown. Check the presence of that signal separately from the timer’s accuracy or behavior. If progress stalls or fails, show the known status and offer recovery such as retry or cancel where the operation supports it. Once a batch finishes, replace progress with a result summary. Give the total and counts by outcome, including failures and cancellations where applicable. Show an actionable cause for each affected item and offer recovery suited to that cause.
  - **Loading motion** — An indeterminate animation can acknowledge active work. Use a waiting label when work is queued if that distinction matters. Stop animation when processing has ended and show the known outcome. Keep it local and brief where possible. Use a static status with reduced motion. If an indicator has a determinate shape, keep animation within the measured value and wait for confirmed completion before filling it. Transition promptly on success, error, or cancellation.
  - **Loading into a result** — When the same items carry into the result, consider a brief transition that keeps them identifiable, such as a stack of photos settling into the completed grid. Start the result transition only after the outcome is available. Keep status readable, offer the result immediately, and use a static update with reduced motion. Verify a completed operation, a delayed operation, and a failure using the same input.
  - **AI processing** — Name observable stages that help users understand the task, such as reading a file or preparing a draft. Change the status when the operation reports the stage. When the stage or remaining work is unknown, use an honest indeterminate message. If processing stops, identify usable partial output and unfinished work. Preserve the input and completed output that a supported retry or resume can reuse. Use COMPOSE-01 for streamed responses.
- **Verify** — Test a slow or stalled step and a failed operation. Compare the indicator and status with the reported operation state. Check for a filler animation or minimum display time that holds back a ready result, failure, or cancellation. Check reduced motion and status announcements. Interrupt an AI task and check stage accuracy, usable partial output, and retry or resume behavior. In a mixed batch, finish a successful item while another is pending. Check that progress remains until the last outcome is known. Check that the final counts match the outcomes and recovery applies only to the intended items.

## Dashboard overview

### OVERVIEW-01 — Metric emphasis and scope

- **When** — A dashboard overview supports a main task and presents metrics that matter at different levels.
- **Avoid** — Giving every metric the same size and badge by default or spending the page heading on a greeting while hiding the data's scope.
- **Do** — Give the task's lead metric more space or stronger typography. Use the space for a useful breakdown if available. Keep supporting metrics readable and use badges only for meaningful changes or statuses. Put the overview's purpose and relevant date range where users will see them.
- **Verify** — Ask which metric answers the main task and inspect whether it stands out at target widths. Change the date range and confirm metric values, comparisons, and headings reflect their data scope.

## Color and surfaces

### COLOR-01 — Color roles and emphasis

- **When** — Color treatments compete with the main action, metric, or data encoding.
- **Avoid** — Assigning saturated backgrounds or gradients without a distinct role. Watch for differently styled navigation bars, competing icon fills, and large saturated panels that draw attention from their own actions.
- **Do** — Use shared theme tokens across the header, navigation, and content. Give equivalent icons consistent treatment and keep the selected destination distinct. Use neutral and quieter structural surfaces. When decorative backgrounds, icons, or badges compete with a clear primary action, reduce their saturation or area. Consider moving the accent from a competing panel to its action. Treat 60–30–10 as a rough comparison of visual weight. Preserve semantic colors, data encodings, and cues beyond color.
  - **Neutral roles** — Give canvas, raised surfaces, borders, and secondary text neutral tokens with enough separation for their roles. Tune their undertone against the product palette and appearance. Verify the actual contrast and grouping, including in dark and high-contrast appearances where supported.
  - **Gradients** — Assign each gradient a purpose, such as a brand illustration or meaningful data encoding. Compare its visual weight with the primary action. Check the rendered blend and any text or controls over it using SCREEN-04.
  - **Competing accent roles** — Check accent area, saturation and contrast in the same viewport. Identify whether each prominent region communicates action, selection, urgency, data, or decoration. Tone down the strongest competing secondary treatments when they obscure task priority. Preserve meaningful differences and accessible contrast.
  - **Brand and meaning** — Assign brand emphasis and semantic roles independently. When the brand color fails contrast in a functional role, keep it where its visual purpose and contrast permit. Give interactive text, controls, and focus suitable role tokens for their actual backgrounds and states. Consider a tuned brand shade or a compatible color. If a brand accent resembles a destructive or error color, keep routine and destructive actions on independent role tokens. Give the destructive action a clear action-and-object label and a distinct treatment within its action group. Test routine and destructive actions together.
  - **Dark appearance** — Tuned theme values can keep strongly saturated fills from dominating dark surfaces. Adjust saturation, lightness, or area as needed. Preserve contrast and the intended differences between accents, statuses, and series.
- **Verify** — Compare which areas draw attention at reduced size or with a slight blur. Identify each repeated accent and verify that its role warrants that emphasis. Compare a neutral treatment for supporting elements when they compete with the main action. In each supported theme, check contrast, selected navigation, status cues, and visibility of the priority element. Compare routine and destructive actions side by side and check saturated accents on their actual dark backgrounds.

### SURFACE-01 — Elevation and corner radius

- **When** — Surface treatments and corner shapes help users recognize roles, selection, or overlapping layers.
- **Avoid** — Giving inline controls and floating surfaces the same shadow, or applying one corner radius to elements of very different sizes without checking the result. Avoid stacked shadows, glows, blur, or glass treatments that obscure boundaries or imply the wrong layer. Avoid stacking separation cues such as a background change, extra spacing, a border, or a shadow when they repeat the same signal and compete with content.
- **Do** — Use the product's elevation and radius tokens. Consider a soft shadow for an element that floats above content, such as a floating add button. For inline form or card controls, start with their existing surface treatment. Use the cues needed to show the boundary or layer. Combine them when they serve distinct purposes, such as showing elevation and visible focus. Preserve cues that identify controls and selected items. Choose radii for each component’s scale and role. For evenly inset nested surfaces with matching rounded outlines, use an inner radius close to the outer radius minus the inset, with a minimum of zero. Keep established shapes for pills, circles, or surfaces with intentionally distinct geometry.
  - **Shadow direction and strength** — Compare surfaces at equivalent elevation. Choose offset, softness, and strength that clarify overlap at the delivered size and appearance. A quiet close shadow can define an edge while a softer shadow suggests lift. Combine them only when the boundary and depth remain clearer. Use a surface tone or visible edge when the theme makes shadows ineffective.
  - **Translucent surfaces** — Use translucency where showing the layer behind helps convey context or depth. Keep the foreground and boundary readable as the backdrop changes. Increase opacity or add a backing surface or scrim if the backdrop can defeat contrast. Use an opaque surface when consistent legibility requires it.
  - **Selection cues** — Start with the selection pattern for the control and its [platform](platforms.md). Use only the cues needed to make the selected item identifiable. Check for redundant fills, borders, stripes, and icons. Keep cues that communicate distinct status or focus, and keep combinations needed for accessible selection or forced-colors rendering.
- **Verify** — Compare inline and floating controls in context and across supported themes. Inspect nested corners at different widths. Check translucent surfaces as light, dark, and detailed content passes behind them, including during scroll where applicable. Confirm corners and surface effects leave labels and state cues visible. Check what each cue communicates at shared boundaries and in selected groups. Use SCREEN-04 to compare the rendered interaction states.

## Registration and button feedback

### REGISTER-01 — Account creation and alternatives

- **When** — A registration form offers account creation alongside sign-in, provider, or guest options.
- **Avoid** — Giving every route primary styling, labeling the main action “Submit,” or compressing touch targets to fit extra choices.
- **Do** — Make the action that matches the form's intent easy to identify. Use an outcome label such as “Create account.” Group alternatives and give each a clear label, such as “Continue as guest.” Use the product's touch-target standard. If none exists, aim for a hit area at least 44 CSS pixels high and wide on the mobile web.
- **Verify** — Match labels to destinations. Test each eligible route with keyboard and touch at a narrow viewport and check target sizes and spacing.

### BUTTON-01 — Activation and state feedback

- **When** — A button needs distinct feedback for hover, focus, activation, loading, or unavailability.
- **Avoid** — Relying on hover alone, shifting nearby content on press, or making a pending action look available for another submission.
- **Do** — Use visible focus and distinguish hover on devices that support it. Show immediate press feedback, such as a fill change. If the product supports motion, consider a subtle scale change or a brief decelerating ripple. Distinguish disabled and loading states while preserving the action's name and identifying pending work. When a prerequisite is unmet, explain it in visible text next to the action. Point to the input or permission that enables the action where possible. For fixable form errors, consider keeping submission available to reveal the errors and focus the first affected field. Keep the primary action in a predictable relative position across loading, validation, and content changes. Use fixed placement only when the layout benefits from it. During submission, communicate busy status and preserve focus and button size. Name the intended action and its object when the object is unclear. For a consequential action, make the label distinguish preparation or review from commitment.
  - **Animated controls** — Keep the action recognizable throughout the transition. Keep its name stable while the action is unchanged. When the available action genuinely changes, such as Play becoming Pause, update the visible and accessible names together with the state. Keep focus and the hit area stable and convey the same meaning with reduced motion. For a button that transforms from a label to a progress or confirmation mark, keep its layout slot stable. Fit the changing visual inside that slot so nearby controls stay in place. Show confirmation once the outcome is known.
- **Verify** — Test hover, keyboard focus and activation, touch, pending, and disabled states. Check reduced motion, label readability, placement across states, and behavior during repeated activation. Compare the button and its neighbors before activation, while pending, and after success or failure. Interrupt any transition and confirm that visible and accessible meanings still match the current action. Attempt submission with a missing prerequisite and check that the correction is reachable without hover. Read action labels out of context in the keyboard or screen reader sequence and compare their promised effects with the next actual step.

### BUTTON-02 — Contextual sizes and action-group balance

- **When** — Buttons appear in contexts with different density or sit next to other actions.
- **Avoid** — A size that crowds a table, undersizes the primary form action, or changes perceived priority simply because one label is longer.
- **Do** — Use shared button sizes suited to the context. Start with compact controls in dense toolbars or rows, standard controls in ordinary forms, and larger controls when the task or touch use benefits. Preserve usable hit areas. In groups, align equivalent sizes and edges. Style shortcuts according to the priority of their actions in the current task. Use content-width buttons where labels and priorities differ. Consider equal widths for peers with comparable weight when both labels fit. Let a long label wrap and the button grow where the context allows. Reflow the action group in task order when a row no longer fits. Keep the full action meaning visible and leave room for icons, busy indicators, and focus treatment.
- **Verify** — Compare the same button roles in dense and spacious contexts. Check touch bounds independently of visible size. Test short and long labels, translations where supported, enlarged text, and the narrowest layout. Check that a long label in its pending state still fits without crowding its neighbors or obscuring its meaning. Confirm that equivalent actions look related and that primary and secondary priorities remain clear.

## Tables and checkbox lists

### TABLE-01 — Row actions and overflow

- **When** — Repeated action controls crowd table rows or make the data hard to scan.
- **Avoid** — Putting every action in each row at equal weight, or replacing labels with unexplained icons.
- **Do** — Keep frequent actions directly available and group secondary actions in a row-specific “More actions” menu. Use recognizable icons with accessible names where space is tight. Add descriptive tooltips on hover and keyboard focus when useful. Keep menu item labels visible. Separate destructive actions from routine controls and retain their safeguards. See SCREEN-05 and CONFIRM-01. Leave a visible row menu trigger for touch and keyboard users.
- **Verify** — At the narrowest supported width, find primary and secondary actions and confirm they target the intended row. Open and dismiss the menu by touch and keyboard, and check that focus returns to the trigger.

### TABLE-02 — Compare rows when space changes

- **When** — People compare table values across rows, over long lists, or at narrow widths.
- **Avoid** — Losing column meaning while scrolling, removing sort controls on mobile or compressing every column until values are ambiguous.
- **Do** — Keep headers in reach on long tables. Indicate the sorted column and direction visually and programmatically. Prioritize identity, comparison value and state according to the task. If stacking rows, keep comparable values aligned, label ambiguous fields and provide access to omitted details. Preserve a scrollable grid when comparing many columns is essential. Highlight meaningful differences between equivalent values. Keep units and baselines consistent, and explain any emphasis without relying on color alone.
  - **Comparable numbers and density** — Align comparable numeric values at a common edge and use tabular numerals when inconsistent digit widths hinder scanning. When offering density choices, change table spacing and row height together while keeping text and targets usable. Apply a view’s density preference to its table and leave related form controls independently sized.
- **Verify** — Sort both ways, scroll beyond the first screen and compare two rows with long names at narrow width. Check that field meanings, sort order and omitted details remain available. Compare equal and different values and check that emphasis reflects the actual comparison. Compare amounts of different lengths. Change table density where available and repeat row selection and editing with touch and keyboard.

### CHECKBOX-01 — Placement alongside labels

- **When** — A list mixes short labels, wrapped labels, or headings with descriptions.
- **Avoid** — Changing the checkbox's side across equivalent rows or centering it beside a long body of text so its label is hard to identify.
- **Do** — Use one placement across equivalent rows. Consider placing the checkbox before its label in the reading order. Center it against short single lines and align it near the heading or first line of multiline labels. Associate the control with its label and keep embedded links independently operable.
- **Verify** — Inspect short and wrapped labels at narrow widths and enlarged text sizes. Toggle with the checkbox, label, and keyboard. Confirm that following a policy link does not change selection.

## Touch targets

### TOUCH-01 — Tap areas and scroll gestures

- **When** — Users tap small icons, checkboxes, or cards, especially in crowded or scrollable layouts.
- **Avoid** — Limiting a target to the visible icon, overlapping nearby targets, or opening a card when the gesture becomes a scroll.
- **Do** — Add invisible hit-area padding where there is room, keeping neighboring targets separate. Make the checkbox label activate its control. A card with one destination can use its surface as a link. Keep any secondary controls independent and outside that link's hit area. Cancel activation when a gesture becomes a scroll. When a card contains both a primary destination and a secondary action, give the destination and each secondary control distinct focus stops and targets. Keep secondary controls out of the primary link markup and prevent their activation from opening the card.
  - **One-handed reach** — On mobile, place frequent actions within comfortable reach while respecting platform placement, the task order, and the safe area. A bottom action can suit a short sheet if it stays reachable with longer content and a visible keyboard. Avoid moving navigation or close controls away from established positions solely to reduce reach.
- **Verify** — Tap the center and edges of targets, nearby gaps, and checkbox labels. On the smallest supported phone, repeat frequent actions one-handed and check that the keyboard and system gestures leave them accessible. Test the card link and any secondary controls with touch and keyboard. Start a scroll on a card and confirm it stays closed. Open a card by its primary target, then activate an embedded action such as Favorite. Confirm that each action fires once, with the expected navigation or state change, by keyboard and touch.

## Cards and galleries

### ACTIVITY-01 — Context, key metric, and route

- **When** — An activity card combines the participant, activity details, metrics, and a route map.
- **Avoid** — Repeating context in several rows or giving all metrics equal emphasis when one answers the main question.
- **Do** — Group the participant and activity context. Consider a short line combining activity type and time if both stay readable. Emphasize the metric users need first, such as duration for elapsed effort, with secondary metrics and units nearby. Align location information with the map when useful and keep it readable without the map image. Show achievements when the activity data supports them.
- **Verify** — Check that users can identify whose activity it is, read the key value and units, and find the location. Test narrow layouts, missing routes, and supported themes.

### CARD-02 — Card groups, labels, and values

- **When** — A collection of cards, or content within a card, needs to make groups, repeated values, or amounts easy to scan.
- **Avoid** — Framing every element, dividing every row, or nesting panels that compete with content. Check decorative vertical stripes on selected rows and accent borders on cards and alerts. Include edges drawn with inset box shadows or painted pseudo-elements. Avoid a prominent amount with no explanation of what it represents or whether it is available.
- **Do** — Use cards where boundaries clarify an item, group, or action. Use tight spacing within groups and larger gaps between them. Outline a card when its boundary carries meaning. Keep outlines that identify controls, selection, and keyboard focus. Apply SCREEN-02 to internal dividers and SURFACE-01 to combined surface cues. Group identity, statistics, and actions in profiles. Keep property types near titles. For repeated specifications or installments, consider rows with aligned labels and values. On a payment card, label the amount and currency, state whether it is available, and distinguish unpaid, partial, and completed installments using text and visual cues. If showing a count of paid installments, count only completed ones.
  - **Removing a wrapper** — Use alignment, typography, and spacing to maintain the grouping when a wrapper adds little. Recover its padding for readable content or reachable actions where useful. Keep the controls, interaction states, and any boundary users need to understand the item.
  - **Accent edges** — Keep an edge when it helps identify a boundary, meaningful status, platform selection, or visible keyboard focus. Pair status color with a readable label or another accessible cue. When an accent edge adds visual weight alone, use the existing surface or selection treatment.
- **Verify** — Check long labels, narrow layouts, enlarged text, and supported themes. Confirm each visible edge helps readers distinguish items or recognize a control or state. Compare accented and unaccented peers and applicable selected and focused states. Check that labels and values read as a group across nested surfaces. When testing a flatter layout, compare usable content space and group recognition with the original at the same width. Check the amount, availability, installment statuses, and progress count against actual data in each relevant state.

### GALLERY-01 — Preview and selection of media

- **When** — Users browse several photos or videos and may want to choose a particular view.
- **Avoid** — Using identical dots as the only way to choose among media whose content matters, or using a gallery indicator that disagrees with the visible item.
- **Do** — Consider labeled thumbnails that preview each item. Mark the selected thumbnail and distinguish videos with a play cue and an accessible label. Keep visual and exposed selection synchronized with the item that actually settles in view. During an unfinished swipe, preserve a clear distinction between scrolling progress and committed selection. Reconcile the indicator when the drag is released, canceled, or reversed. A position indicator can suit a short sequence when users only need to know where they are. If indicators are interactive, provide usable touch targets.
  - **Carousel emphasis** — The active card can stay sharp while neighboring cards shrink or soften. Keep selectable previews and their labels legible. Use MOTION-04 for moving stacks or slides. Use an explicit selection cue that also works with static cards.
  - **Carousel navigation** — Apply STRIP-01 when showing a sliver of the next item can reveal more content without obscuring the active item. Keep pagination legible over adjacent imagery. Provide reachable, labeled previous and next controls when users need an alternative to swiping.
  - **Controls over media** — Keep carousel arrows, pagination, and pause controls legible over each slide. Put them on their own surface or add a suitable backdrop when the media changes contrast. Preserve usable targets and visible focus over actual light, dark, and busy crops.
  - **Automatic rotation** — Use manual browsing when users need time to compare or read. If rotation supports the task, allow enough time for each item and provide a visible pause and resume control. Pause when focus enters or the pointer hovers. After a manual change or explicit pause, wait for intentional resume. Preserve the current item on pause and continue from it on resume. Default to manual control with reduced motion. Keep carousel rotation independent of playback inside a slide.
  - **Keyboard navigation** — Make named previous and next controls keyboard-operable. If the carousel supports arrow-key navigation, scope it to the relevant focusable control or group. Preserve normal arrow behavior in text fields, video controls, and other nested widgets. Keep focus on the invoking control unless the navigation explicitly moves it.
- **Verify** — Select media by thumbnail, keyboard, and touch. Swipe between items where supported. Check that the current item stays clear, thumbnails remain reachable on narrow screens, and video plays only through its intended control. Change selection rapidly in both directions. Interrupt or cancel a swipe where supported, and repeat after resizing. Compare the settled item with the visible and accessible indicator. Check that emphasis, selection indicators, and keyboard focus still identify the intended items. Check each control and focus state against representative light, dark, and busy media crops. Reach the last item without swiping. Move through the carousel by keyboard, then use arrow keys in an unrelated field or nested player and verify that the carousel stays put. If rotation exists, read the longest item, focus or hover within the carousel, and pause, navigate, and resume. Check that users keep their place and can use the carousel with reduced motion.

### MAP-01 — Marker collisions and result selection

- **When** — A map presents selectable locations or links them to a list of results.
- **Avoid** — Overlapping markers that hide locations or steal input, labels detached from their locations, and the map and list pointing to different selected results.
- **Do** — Manage collisions with clustering, label priority, or a way to disambiguate coincident locations. Keep a selected marker or its selected cluster and label distinguishable. Preserve accurate geographic anchors. Where a list accompanies the map, synchronize selection in both directions and make the matching item discoverable. Keep keyboard and touch users able to reach clustered or obscured results through a cluster control or equivalent list. Keep pan or zoom sequences from moving focus unnecessarily. If a displayed position is approximate, show its known uncertainty with a labeled radius or a readable status. Keep the position distinct from precise fixed destinations and from stale location data.
- **Verify** — Place several locations close together and include two with identical coordinates. Zoom, pan, select from each surface, and check that affected results remain reachable. Check marker labels, target overlap, and the fit of the selected result near viewport edges. Repeat with keyboard and touch where supported. Simulate precise, coarse, and stale location readings and confirm that the visual and exposed position cues reflect the available data.

## Form controls

### FORM-01 — Progress through a multi-step form

- **When** — A longer form has meaningful stages and users need to know what remains.
- **Avoid** — Splitting a short form just to add a step indicator, showing only unlabeled dots, or marking incomplete steps as done.
- **Do** — Group fields into meaningful steps, such as contact details and delivery address. Name the current step and distinguish completed and upcoming steps. Show the position and total when the path is known. For conditional flows, update the indicator when the path changes. Keep Back and Next or the final action easy to find.
- **Verify** — Move forward and back, including after changing an earlier answer that alters the path. Check step labels, completion states, and totals against the actual form. Check that the current step is understandable without color.

### FORM-02 — Compact fields and persistent labels

- **When** — A form needs to stay easy to scan and explain what is expected before entry.
- **Avoid** — Removing labels to save space, shrinking touch targets, or using placeholders that disappear and leave the entered values unidentified.
- **Do** — Reduce redundant gaps before reducing targets. Keep a readable label associated with each field in empty and populated states. Use placeholders for examples or hints when needed. In a capture with only text inside the field, check whether the text is a persistent visible label. Verify what remains visible after entry or autofill. Mark optional fields and present any required format or units before entry. Associate instructions with the field. Consider a floating label that stays visible when the field is focused or filled, with reserved space for both label and value. Keep it raised whenever a value is present, including a restored or autofilled value after focus leaves. Give inline help and errors their own space. Use the product's touch-target standard and keep labels, errors, and units readable. Set meaningful input type, input mode, and autocomplete hints. Keep browser-autofilled values readable in each theme.
  - **Decision groups** — Group fields by the decision they support. Put choices that change which fields apply before the affected fields. Expose each group’s purpose in its visible heading or field labels and keep unrelated input intact when a group changes.
  - **Related inputs** — Offer a named swap action when reversing the order of two values is common and valid. Swap the paired values and their associated identifiers together. Recalculate dependent choices and explain any newly invalid value. Keep unrelated input.
- **Verify** — Follow the task in reading and keyboard order. Change a controlling choice and verify only the affected inputs change. Swap a populated pair twice and check dependent values, focus, unrelated inputs, and the submitted order. Check empty, focused, filled, autofilled, and invalid states on a narrow viewport. Test long labels, enlarged text, keyboard open, and reduced motion if labels animate. With a filled, autofilled, or invalid field, compare the visible label bounds with the value and message while focused and after blur. Confirm the label stays associated with the input, then check that users can identify fields after entry and find optional status and required formats before typing.

### CHOICE-01 — Switches and checkboxes

- **When** — A binary choice either changes a setting immediately or records a selection for a later action.
- **Avoid** — Using a switch that appears to change a setting immediately when the choice takes effect only after submission.
- **Do** — Use a switch for an immediate on or off setting. Use a checkbox for a selection or acknowledgment submitted with the form. Give each control a clear label and expose the checked state. If an immediate setting cannot save, show the failure and reflect the saved state. For a two-state theme switch, map each position and label to a rendered theme. If the product offers a third choice such as “System”, use a control that exposes all three choices. Distinguish the saved preference from the currently rendered theme.
- **Verify** — Change the switch and confirm when the setting applies. Check and uncheck the form option before submission and confirm the submitted value. Test label activation, keyboard controls, and failed saves where relevant. For a theme setting, compare the control state with the rendered theme after toggling, reloading, and changing the system theme if it can affect the result. Repeat a rapid reversal during any theme animation.

### CHOICE-02 — Visible choices and dropdowns

- **When** — Users select one or more options from a list.
- **Avoid** — Hiding a short set of options users need to compare, or using a long radio list that makes relevant choices hard to find.
- **Do** — For a short list, show radio buttons for one choice and checkboxes or selectable chips for multiple choices, especially when users need to compare alternatives. Keep choices and current selections visible when space permits. For large sets that benefit from a searchable picker, show current selections as a readable summary outside the picker and allow individual removal where practical. Keep comparison details, such as prices, next to their options. A select can suit a compact form with familiar options when seeing all choices together adds little. Use search or keyboard type-ahead when a long or unfamiliar list would otherwise require scanning many options. If users already know a valid value and the field accepts direct entry, support typing or paste. Keep valid options discoverable for users who need to browse. Label the group and make the current choice clear.
  - **Component choice** — Check option count, label length, available space, comparison needs, and how often users change the value. Show a small set directly when users compare or switch it frequently and each choice fits legibly. Prefer a labeled dropdown for familiar, infrequently changed options when a visible group would crowd the task. Use lookup for a long set. Check the narrow layout and walk both a first choice and a typical change before settling on the control.
  - **Radio animation** — Keep the selection mark inside a stable control slot. Preserve row size, label alignment, focus, and the hit area as selection moves. Show the selected option immediately when reduced motion is active.
  - **Segmented controls** — A segmented group can present a short set of mutually exclusive values or modes. Use selection semantics that match the effect. Expose a field choice as a named group with one selected value. For a mode that immediately changes the same view, expose the active mode and preserve the work context. Use TAB-01 when the control switches related panels. Use navigational links and expose the current destination when it changes pages.
- **Verify** — Compare options and change the selection by keyboard and touch. Find a known option well down the list through the available lookup or direct-entry path. Check the committed value. Check long labels, narrow layouts, and agreement between the visible choice and the submitted value. Select several options, reopen any picker, remove one, and check the summary, exposed selection states, and final values. For segments, confirm the exposed choice, mode, panel, or destination matches the actual result. Select adjacent radio options in quick succession. Check that the mark, exposed choice, and submitted value agree, and that adjacent targets stay in place. Repeat with reduced motion. For menu behavior, apply PICKER-01.

### DATE-01 — Known dates and date exploration

- **When** — Users enter a known date or choose dates by comparing weekdays, availability, or ranges.
- **Avoid** — Making a calendar the only path to a known date, especially one far from the current month. Avoid a typed-only field when users need to compare available dates.
- **Do** — Allow direct entry for a known date, such as a date of birth. Show the expected locale-specific format and support typing and paste. For exploratory selection, provide a calendar with accurate weekdays and clear availability. If users must explore dates across years, provide a direct year or month jump that preserves the date context. For ranges, distinguish the start, end, and intervening dates. Keep typed and selected values in sync if both paths are offered. Offer presets for common ranges. If dates often span adjacent months and space permits, show both months. Use a touch-friendly sheet when a popover would crowd dates and controls. Give a reason for unavailable dates where useful and point to the next valid option. Echo ambiguous dates in words and show the relevant time zone when the selection includes a time across zones.
  - **Date-specific details** — When a date affects price, appointment capacity, or availability, show the supported detail beside the date or in an accessible detail view before selection. Keep the date readable and make unavailable dates discernible beyond color. Label estimates and unknown data clearly.
  - **Context while scrolling** — In a scrolling month picker, keep weekday labels visible while date rows remain in view. Keep selected dates or range endpoints available in labeled fields or a compact summary when their cells move offscreen. Make the displayed month and year clear. Reserve space for pinned labels so they leave dates and focus visible.
  - **Calendar arithmetic** — Use the selected calendar system, locale, and time zone where applicable. Match day numbers and weekdays to the actual month and year. Distinguish out-of-month cells from current-month days. Reject impossible typed dates with a specific correction. When a month or year change makes the selected day unavailable, apply a defined rule and make the resulting selection clear. Prevent silent rollover into another month.
  - **Range drafts** — Show an unfinished range from the chosen start to the focused or hovered date when useful. Distinguish that preview from the applied range. Give users a keyboard and touch path to set both endpoints. If the picker uses Apply, dismissing it leaves the prior range in effect.
- **Verify** — Enter a distant date and correct an invalid date. If cross-year browsing is in scope, use the available jump to reach a distant year and confirm that the displayed and selected dates stay clear. For Gregorian calendars, test February in a leap year and a common year, April 31, and the December to January transition. Change month with a late-month day selected. Check day placement, entered and submitted values, and any defined selection change. Select a cross-month range where supported. Scroll until both selected endpoints leave view. Check weekday alignment, visible selection context, and keyboard focus at the edge of the calendar viewport. Check keyboard access and date-specific details by keyboard and touch. Check that details agree with booking terms after a date change. Verify that presets and display agree with the applicable date and time zone around day boundaries. Begin a range, preview a different end, then dismiss. Compare the visible range with the applied range. Reopen and complete the range by touch and keyboard.

### NUMBER-01 — Approximate and exact values

- **When** — Users need an exact number, a digit string such as a phone number, or a precise value within a range they can explore.
- **Avoid** — Requiring users to reach an exact amount by dragging a slider or letting a rough slider step silently round a valid typed value.
- **Do** — Provide an editable numeric input for exact values. Add a slider when it helps users explore the range. Use the same value, bounds, and permitted precision across controls. Show units and any meaningful increment. Let users finish typing before correcting an incomplete number. Give a slider a clear name, current value, bounds, and visible movement range. Use discrete steps when the domain has distinct choices. Keep step markers useful for orientation without crowding individual values.
  - **Numeric keypads** — Prefer the native input or keyboard if it fits the task. When a custom keypad is needed, update the visible value or its masked representation as each digit is pressed. Preserve masking for protected input. Give deletion and correction their own reachable, labeled controls. Support physical keyboard entry and editing where available. Preserve leading zeros when entering an identifier such as a phone number or access code. Apply OTP-02 to one-time codes.
- **Verify** — Enter a valid value between typical drag positions and move the slider with keyboard and pointer. Test both bounds and invalid precision. Confirm the displayed value, slider position, and submitted value agree. With a keypad, enter several digits, correct one, delete back to empty, and try the same with a physical keyboard. Check leading zeros for identifiers and confirm the actual value. Check an intermediate and a discrete value with keyboard and pointer. Compare visual position, spoken value, and the final accepted value.

### NUMBER-02 — Linked numeric fields and precision

- **When** — Editing either of two or more numeric fields recalculates the others, as in unit conversion or amount and quantity entry.
- **Avoid** — Repeatedly converting an already rounded display value, overwriting the active field as the user types, or repopulating a field just cleared by the user.
- **Do** — Treat the latest intentional edit as the source for that update. Recalculate derived values from the unrounded source and apply readable rounding at display or at the documented commit boundary. Make units and relevant precision visible. Preserve the active text and caret while typing, including valid intermediate edits such as an empty field, minus sign, or decimal separator. Clear dependent values or mark them unavailable when the source is cleared or incomplete. Recalculate once from a new valid edit and prevent feedback cycles.
- **Verify** — Enter a value that produces a repeating decimal. Edit the middle of the active field, clear it, and enter a new value. Alternate fields repeatedly and compare the display and committed values with the intended precision. Check for unexpected caret movement, oscillation, stale derived values, or accumulated rounding.

### VALIDATE-01 — Error timing and recovery

- **When** — An input can look invalid while the user is still entering a value, such as an email address.
- **Avoid** — Showing an error on the first keystroke or leaving an error visible after the user has corrected the value.
- **Do** — For initial entry, check after the user leaves an edited field or tries to submit. Put a specific correction next to the field, such as “Include an @ sign in your email address” when it is missing. Associate the message with the field. Recheck edits after an error appears and clear it as soon as the value is valid. For multiple errors on submit, move focus to the first invalid field or to an error summary that links to the fields in a long form. Keep the field-level messages and preserve values. Give success feedback only when validation can confirm something useful, such as the availability of a name.
  - **Remote checks** — Indicate when eligibility or availability is being checked. Keep correction available where practical and discard results for superseded input. If the check cannot run, distinguish an unavailable check from a confirmed invalid value.
- **Verify** — Type a partial address, leave the invalid field, correct it, and submit. Check blank required fields on submit. Verify the error appears at the intended time, gives the correct guidance, and can be found with the keyboard and a screen reader. Check server-rejected input and a long error message at a narrow width. Confirm entered values remain, messages can wrap, and the action stays reachable. Edit during a delayed availability check. Return two results in reverse order and simulate an unavailable validator. Check that the field reports the state of its current value.

### VALIDATE-02 — Password requirements during entry

- **When** — Users enter a password to sign in, create an account, or change a credential.
- **Avoid** — Revealing requirements only after rejection, styling unmet requirements as errors during initial entry, or implying that a strength rating guarantees acceptance.
- **Do** — Mask the password initially and provide a visible reveal control with an accessible name that follows its show or hide state. Allow paste and password-manager autofill. When users set a password, show the actual requirements before entry starts. As users type, mark met requirements with text or accessible status cues. If a strength estimate is useful, label it, explain the rating with actionable guidance, and keep it distinct from acceptance checks. Use actionable validation errors. When a user can reset a forgotten password, keep the recovery entry findable beside sign-in.
- **Verify** — Check empty input, partial entry, paste, and correction. Compare displayed requirements with the accepted rules. Check that updates are understandable without color and do not interrupt typing. Toggle visibility in both directions with keyboard and touch and confirm the value stays intact. Test a password-manager-generated value and follow the available recovery path with a test account.

## Flight search

### FLIGHT-01 — Trip type, route, dates, and passengers

- **When** — A flight search form combines several choices that affect the route or dates.
- **Avoid** — Giving unrelated search actions equal emphasis, crowding every field into one group, or showing dates in an ambiguous numeric format.
- **Do** — Apply FORM-02 to group the route, dates, and travelers. Put trip type before fields it changes. Keep field labels clear when removing decorative icons. Use a clear date or range label, such as “15–16 November” for those dates. On a simple route, apply the related-input swap in FORM-02 to origin and destination. Make the flight search action easy to identify.
- **Verify** — Switch trip type and check date requirements. Swap the cities and confirm the search uses them in the new order while preserving unrelated choices. Check date ranges, travelers, and the flight search action at target widths.

## Confirmation, empty states, and search

### CONFIRM-01 — Irreversible destructive actions

- **When** — An accidental action would permanently remove a project, folder, or other meaningful data.
- **Avoid** — Vague prompts such as “Are you sure?” or generic “Yes” and “No” buttons. Avoid hiding what will be deleted, making the destructive action the default, or putting Delete beside Save.
- **Do** — Place destructive controls away from routine actions like Save. Name the action and object in the title, such as “Delete folder?” Identify the specific folder or selection and explain which contents are affected and whether recovery is possible. Provide “Cancel” and a specific action such as “Delete folder.” Make dismissal safe and keep the destructive control distinguishable without color. If hold-to-confirm suits the risk and interaction, explain the gesture, show progress and signal when release will confirm. Cancel an unfinished hold on early release, pointer exit or focus loss. Offer an equivalent labeled confirmation and a visible cancel action.
- **Verify** — Use test data to check the named object and deletion scope. Check separation from Save at target sizes. Cancel and dismiss by keyboard and touch. If a hold is available, release early, drag away, interrupt focus, then test completion and the equivalent confirmation. Confirm that dismissal changes nothing and that confirmation affects only the stated items.

### UNDO-01 — Undo a reversible action

- **When** — A completed action such as archiving can be reversed safely and users may trigger it by mistake.
- **Avoid** — Showing a generic success message, promising reversal the system cannot deliver, or hiding the only recovery action before users can reach it.
- **Do** — Confirm what happened, such as “Email archived,” and offer “Undo” in the same notice. When safe reversal is established, treat a missing visible undo in the post-action notice as a recovery gap in that state. Check other recovery routes and whether reversal works separately. Give users time to reach and activate it. If the notice expires, consider a durable recovery path where supported. Report the result of the reversal and keep focus usable. If the action is queued before taking effect, show the pending outcome and when the undo window ends. Cancel during that window by removing the pending action. Report the final outcome after the cancellation window or processing completes.
- **Verify** — Trigger the action and undo it by keyboard and touch. Check that the intended item and list state are restored. Test consecutive actions, an expired notice, and a failed reversal where supported. Cancel just before the deadline in a test environment. Let another action pass the deadline and check that the status and available recovery match the actual outcome.

### EMPTY-01 — Useful next steps for empty views

- **When** — A collection, cart, or workspace is empty and users can take a relevant next step.
- **Avoid** — Showing a blank view, a generic “Nothing here,” or an action users lack permission to take.
- **Do** — State what is empty in context. Offer an available action that fits the task, such as “Browse products” in an empty cart. Distinguish a genuinely empty collection from an active filter, loading, or failure. Show an explanation if there is no available action. Differentiate a first-use empty state from a cleared list or completed queue. On first use, give one primary action and consider a clearly labeled example when users benefit from seeing the result. A completed queue may only need a clear completion message. Keep illustrations and motion when they explain the state, set expectations, or guide the next step. Keep the message and action visible while artwork loads or animates.
- **Verify** — Open a truly empty view and follow its action to the intended destination. Check restricted access and confirm that loading, failure, and filtered results have their own feedback. Confirm that the state and next step remain clear without imagery or motion.

### ERROR-01 — Recover from a missing page

- **When** — A followed link or direct address points to a page that cannot be found.
- **Avoid** — An unexplained “404,” an automatic home redirect, or a decorative error screen that hides the route back to useful content.
- **Do** — State in plain language that the page could not be found. Preserve enough site or app navigation for users to recover. Offer a relevant parent, search, or home route based on what can be determined safely. Keep the recovery visible if artwork loads slowly or motion is disabled. On a public website, return an appropriate missing-page status for an absent route.
- **Verify** — Open an invalid URL directly and follow a broken link from an existing view. Check the message, route, and available recovery in both cases. Follow a recovery action with keyboard or touch. For a public website, check the response status on a direct request.

### SEARCH-01 — Recovery from no results

- **When** — A query returns no matches or only some sources respond.
- **Avoid** — Showing a generic “Nothing found,” discarding the query, or using the same message for a failed search request.
- **Do** — Keep the query visible and editable. Offer a selectable spelling suggestion when there is a plausible correction. If displaying near-match results automatically, identify the term used and offer an exact-match option when supported. Show active filters and a direct “Clear filters” action when relevant. Distinguish incomplete search, including partial server failure, from a definitive zero result. Preserve the query and any usable matches during retry.
- **Verify** — Try a misspelling, a query without a plausible correction, and an over-filtered search. Use each recovery action and verify the new query or filter scope. Test a complete failure and one failed source with and without matches from elsewhere. Confirm that retry retains the original query.

### SEARCH-02 — Suggestions while typing

- **When** — Users can choose from relevant query or item matches before typing a complete search.
- **Avoid** — Presenting distracting, outdated, or ambiguous suggestions, or requiring users to select one before they can submit their own query.
- **Do** — Show a short list of current matches near the field when useful. Use category labels or other details to distinguish similar matches. Consider emphasizing the matching text without relying on color. Make selection and dismissal available with keyboard and touch. Preserve normal query submission. On focus with an empty query, consider recent or popular searches when relevant. Debounce remote lookup and cancel or discard stale responses so suggestions only match the latest input.
  - **Search scope and match context** — Give the search control a persistent name and make its scope apparent before typing. When similar results are hard to distinguish, show a useful matching excerpt or metadata. Provide a labeled Clear action where clearing a query is frequent. Return focus to the field and update the associated results when cleared.
- **Verify** — Type and erase quickly, including during slow responses. Move through suggestions by keyboard, select one by touch, dismiss the list, and submit a query without choosing. Check that each option leads to its stated query or destination. Run a slow request followed by a faster one and confirm the older response never replaces the current suggestions. Find the search control before typing, choose among similarly named matches, then clear the query by keyboard and touch. Confirm that focus, suggestions, and results match the empty query.

## Recognition and discovery

### STRIP-01 — Reveal horizontal overflow

- **When** — A row of items continues beyond the visible area.
- **Avoid** — A perfectly filled viewport that looks like the end, or a swipe-only path to an important item.
- **Do** — Signal more content with a visible next item, labeled navigation or a position cue. Keep the final item fully reachable. Surface essential offers or tasks independently of automatic rotation.
- **Verify** — At widths that fit an exact number of cards, find the next item without guessing a gesture. Reach the last item with keyboard and touch.

### BADGE-01 — Counts, presence, and labels

- **When** — A badge or compact indicator marks a count, state, or other distinction that users need to notice.
- **Avoid** — Badges that repeat information or compete with more important statuses and actions. Avoid using the same dot for different meanings, shifting the parent icon as counts grow or clearing unread items on an unrelated visit.
- **Do** — Reserve badges for distinctions that matter in the view. Use a count when quantity matters. Give presence a separate accessible meaning. Attach a state indicator to the object it describes. For example, place a mute indicator with the affected conversation or player so users can distinguish it from a message status or a mute control. Check the meaning and ownership before proposing changes to badge styling. Reserve space for a capped display and expose the actual count when known. Clear the indication according to the product’s seen or read event.
  - **One status per context** — Read every title, badge, icon, banner and chart marker around the affected object together. Keep a clear status label where the user decides or acts. Use nearby treatments for distinct jobs such as locating a chart event, showing the number of affected items, or explaining the next step. Remove repeated labels and redundant emphasis within the same reading group. Preserve accessible status text and visible changes when the outcome affects the task. Repeat a cue only where its object or action is otherwise out of view. Check pending, complete and failed views for competing or stale status messages.
- **Verify** — Check that each badge helps readers identify something relevant and that priority information remains clear. For unread counts, compare zero, one and large counts. Open a different view, read one item and reconnect. Check that the count reflects actual remaining work.

### AVATAR-01 — Identity when images fail

- **When** — A person or group is represented by an image.
- **Avoid** — Broken images, color-only identification or hiding which members are omitted.
- **Do** — Fall back to stable, name-appropriate initials or a neutral icon when no name is available. Supply a text identity where needed. Limit overlapping portraits in groups and make remaining members discoverable.
  - **Avatars beside text** — Size a repeated avatar slot in relation to the adjacent name and metadata block. Keep the image useful for recognition and leave enough room for labels at enlarged text sizes. Let the text wrap without stretching the avatar or shifting other rows out of alignment.
  - **Avatar crop and shape** — Match the treatment to the identity type and product convention. Use a crop that keeps the face or identifying mark readable. Fit the mark within its slot when cropping would remove useful detail. Keep fallbacks and status overlays within stable bounds. Apply HOVER-01 when stacked avatars expand.
- **Verify** — Try a missing image, a single name, duplicate initials and a large group. Compare avatar and text proportions in compact rows, two-line rows, and rows with long names or enlarged text. Check a tight portrait and a wide logo at their delivered sizes. Check accessible names without repeating adjacent labels.

### RATING-01 — Preview and committed rating

- **When** — Users submit a rating or read an aggregate score.
- **Avoid** — Saving on hover, losing the prior selection after preview or rendering a fractional average as a perfect score.
- **Do** — Separate temporary preview from committed input. Restore the saved value on canceled preview. Provide labeled keyboard and touch choices. Show the numerical average and scale alongside a proportional visual summary.
- **Verify** — Preview another rating, leave without choosing, then select by keyboard. Compare a fractional average, no ratings and a maximum score.

## Day and week calendars

### CALENDAR-01 — Time grid and all-day events

- **When** — People scan a day or week to locate appointments and available time.
- **Avoid** — Centering hour labels between time boundaries, placing all-day items at midnight or scrolling away from a requested event to show the current time.
- **Do** — Align hour labels with grid lines and keep day headings aligned with their columns. Mark the current time on the relevant day with a line and a readable time label. On first opening the current week, bring the current time into view unless a selection or saved position takes precedence. Keep all-day items in a separate pinned row. Let a crowded row collapse with an explicit way to inspect the rest.
- **Verify** — Open the current week, a future week and a linked event outside working hours. Scroll through the day with several all-day items. Check that the visible hour, day and event boundaries still agree and the pinned area leaves room for the schedule.

### CALENDAR-02 — Concurrent events and short durations

- **When** — Timed events share a day column or are too short to fit a full label.
- **Avoid** — Covering one appointment with another, relying on saturated fills to identify calendars or making a five-minute event look an hour long.
- **Do** — Position events by start time and size them in proportion to duration. Divide overlapping intervals into adjacent lanes. Two simultaneous events can use halves and three can use thirds. When lanes become unreadable, offer a focused day or agenda view with every event reachable. Use a narrow calendar stripe and a light tint with legible titles and a text cue for calendar identity. Keep a one-line title where it fits. For shorter marks, expose the full name and time on focus or tap as well as hover.
- **Verify** — Compare five-, fifteen- and sixty-minute events at the same scale. Check partial overlaps, three simultaneous events and back-to-back meetings. Reach each event independently on a narrow display, with a keyboard and without relying on color.

### CALENDAR-03 — Create, move and resize an appointment

- **When** — A time grid supports direct editing.
- **Avoid** — Making the same gesture both move and resize an event, revealing the final time only on release or requiring precise dragging to set a time.
- **Do** — Start a new range on empty space. Move an existing event by its body and resize its end with a distinct trailing handle. Show the proposed start and end while dragging. Snap to the scheduling interval, such as fifteen minutes, and offer direct time entry for other valid values. Provide a non-drag editor and a way to cancel.
- **Verify** — Create a range, move it to another day and resize it across an hour boundary. Check that moving preserves duration, resizing preserves the start and canceling restores the original. Compare the preview with the saved times and repeat through the editor.
