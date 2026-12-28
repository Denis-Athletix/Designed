# Component recipes

Choose recipes for the surfaces present in the task. Compose adjacent recipes only when the journey crosses those surfaces. The build notes specify a starting anatomy and the state notes give fixtures and transitions to exercise. Use the listed rule IDs for the full decision criteria.

## Dashboard

- **Build** — Put the reader's decision first. Give the answer its own visual role, then place the scope, comparison and supporting breakdown beside the answer. Align metric labels, units and baselines for like-for-like comparisons. Make each drilldown open records for the exact selected slice. At narrow widths, put the answer and its controls before the analysis detail.
- **Exercise** — Load populated, zero, unavailable and stale data. Change the period and one filter. Verify that labels, units, results and available actions follow the scope. Return to the previous period and from a drilldown and check that each restores its own context.
- **Rules** — OVERVIEW-01 DASH-01 DASH-02 DASH-07 DASH-08 FILTER-01

## Login

- **Build** — Put the supported entry method and its submit action in reading order. Give alternate methods and recovery a stable location. Use persistent labels, browser autofill and paste. Where a second factor is required, show the destination, resend and alternative route.
- **Exercise** — Submit invalid credentials, recover without retyping the account identifier, and test pending, expired code, resend and success at phone width.
- **Rules** — SIGNIN-01 SIGNIN-02 OTP-01 OTP-02 VALIDATE-01

## Signup

- **Build** — Ask for the information needed for the first result. Show password conditions beside the field and separate optional consent. Put the existing-account route next to account creation and explain any verification step before sending it.
- **Exercise** — Try a duplicate account, weak password, pending verification, interrupted signup and successful return. Check long values and autofill.
- **Rules** — REGISTER-01 VALIDATE-02 FORM-01 UX-08

## Cart

- **Build** — Give each item its identifying variant, amount and local quantity and removal actions. Keep subtotal and checkout together. If adding from a product list, acknowledge the exact item and offer access to the cart while preserving browse position.
- **Exercise** — Add two variants, change quantities rapidly, remove the last item and retry a failed update. Check stock and price changes before checkout.
- **Rules** — CART-01 CART-02 QUANTITY-01 PROMO-01 EMPTY-01

## Checkout

- **Build** — Order the flow by delivery, payment and review decisions as applicable. Put the payable total, fees and commitment action together. Keep guest checkout and payment alternatives discoverable. Show an order reference and next step on confirmation.
- **Exercise** — Verify missing address, declined payment, retry after an uncertain response, and authorized test success. Check that repeated activation produces one intent and preserves valid entries.
- **Rules** — CHECKOUT-01 CHECKOUT-02 PAYMENT-01 PAYMENT-02 UX-05 UX-06

## Search

- **Build** — Pair a named query input with visible result scope, count or status and understandable applied filters. Put removal beside applied values. Show the deciding fact in each result when users compare before opening. Keep a useful image when recognition drives the choice. If suggestions are provided, distinguish them from results and support keyboard selection. In a zero-result state, keep the query and scope visible and give a contextual recovery route.
- **Exercise** — Search, refine, reach zero results, remove the narrowing filter and reopen a result then return. Check loading, stale results and query race handling.
- **Rules** — SEARCH-01 SEARCH-02 FILTER-01 PAGE-01 UX-04

## Settings

- **Build** — Group by purpose and make the affected scope visible. Pick toggles for immediate binary changes and explicit save for groups that commit together. Show inherited values and overrides where applicable. Place reset with the appropriate scope and protect destructive changes.
- **Exercise** — Change a setting, check the affected surface, reopen the page and confirm persistence. Test denied access, pending save, failure, cancel and reset. Verify what the resulting state confirms and which prior prompts or values disappear.
- **Rules** — SETTING-01 CHOICE-01 SAVE-01 CONFIRM-01

## Calendar

- **Build** — Label the visible date range and time zone where it affects the decision. Keep date and time axes, all-day items and current selection anchored. Give overlapping events readable names and a route to detail. Offer a compact agenda when columns cannot preserve meaning.
- **Exercise** — Navigate across a month boundary and back to today. Inspect overlapping and short events, change or cancel a time, and verify an equivalent action for drag.
- **Rules** — DATE-01 CALENDAR-01 CALENDAR-02 CALENDAR-03 DRAG-01

## Table

- **Build** — Keep column headings, identity and comparable data legible. Align numeric values and expose units and sort state. Keep row actions beside the record or in a predictable menu. At narrow widths choose a deliberate scroll region for comparisons or a priority layout with a route to details. State which records bulk actions affect.
- **Exercise** — Sort and filter, select across pages, open a long row, and verify empty, loading and failed data. Check action access at narrow width and while scrolled.
- **Rules** — TABLE-01 TABLE-02 BULK-01 PAGE-01

## Navigation

- **Build** — Put the current area and top destinations in predictable positions, with local navigation subordinate to the destination. Maintain names across widths. Where space is constrained, keep priority destinations visible and provide an accessible route to secondary ones.
- **Exercise** — Enter a deep link, switch destinations and return. Check active state, keyboard order, open and closed menus, long labels and obscured content at the scroll end.
- **Rules** — NAV-01 NAV-02 NAV-03 TAB-01 UX-01 SCREEN-12

## Form

- **Build** — Order fields by the user's decision. Keep visible labels, relevant instructions and errors near their fields. Use the appropriate input and keyboard type. Give long forms clear sections or steps, preserve entries during back and recovery, and make commitment explicit.
- **Exercise** — Focus, fill, blur and submit a representative field. Test invalid, corrected, pending, rejected and successful submission. Where review is supported, go back and apply after revising the proposed value. Check that the result identifies the saved item and value and the prior preview is gone. Repeat with long values and the keyboard open where relevant.
- **Rules** — FORM-01 FORM-02 VALIDATE-01 SCREEN-09 BUTTON-01 UX-04 UX-05

## Upload

- **Build** — Offer a named file picker alongside any drop area. Show limits at selection. For each file preserve its identity, progress and outcome, and place remove, replace or retry beside the affected row. Show accurate batch totals once all outcomes are known.
- **Exercise** — Test unsupported types, oversized files, cancellation, mixed success, retry of one failure, and additional uploads while existing transfers are active.
- **Rules** — UPLOAD-01 UPLOAD-02 LOAD-03 DRAG-01

## Media

- **Build** — Make the asset focal and attach transport and captions to the owning asset. Make playback and position visible. Preserve position when appropriate and offer accessible controls for seek, volume, caption selection or zoom as applicable.
- **Exercise** — Start, pause, seek, switch assets and return. Check buffering, unavailable media, transcript reading position and overlay legibility over representative frames.
- **Rules** — MEDIA-01 MEDIA-02 MEDIA-03 MEDIA-04 GALLERY-01

## AI chat

- **Build** — Put input, attached context and send or stop actions together. Show progress based on observable work and keep partial output readable if it helps. Distinguish user input, generated output and verified evidence. Put copy, edit, retry or confirmation at the object each action affects. Make consequential actions reviewable before they take effect.
- **Exercise** — Send a prompt, interrupt a slow response, retry a failure and navigate away and back. Check draft, context, partial response and reading position. Use a long response to test scroll and focus.
- **Rules** — CHAT-01 COMPOSE-01 LOAD-03 UX-02 UX-06

## Notifications

- **Build** — Pair delivery and placement with the action required. Use brief feedback for completed reversible work, and keep recovery and consequential decisions available until resolved. For an inbox, show the affected object, event, time and unread state with a meaningful destination.
- **Exercise** — Confirm success and undo, trigger a durable error, open a notification whose destination has changed and mark an item read. Check focus, announcements and repeated messages.
- **Rules** — FEEDBACK-01 FEEDBACK-02 BADGE-01 INBOX-01 UNDO-01

## Onboarding

- **Build** — Work backward from the first useful result. Ask for permissions or setup in context and give optional setup a visible skip or defer route. Show progress for meaningful steps and make the completion handoff land at the result or next task.
- **Exercise** — Start fresh, skip optional setup, decline a permission, leave halfway, resume and complete. Check return behavior, narrow-width action fit and reduced motion.
- **Rules** — ONBOARD-01 FORM-01 UX-04 UX-05 UX-08
