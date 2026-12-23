# User journeys

Start with a task the user wants to complete and a concrete end condition. For example, “Find policy settings and save a change” ends when the change is confirmed and persists. Map the entry point, prerequisites, choices, handoffs, and outcome. Walk the usual path first, then try the alternate, interrupted, or failed paths that could affect this task. Limit the walk to safe or authorized states.

Use representative populated content and exercise applicable interactive states, including expanded disclosures and populated error lists. Use existing examples or authorized test data for failures. Stop before unauthorized submissions or changes. Record the view, state, viewport, and observed behavior, including what becomes clipped, obscured, or hard to reach. Mark inaccessible states and input methods unverified and state why. For web overflow, use [Measurements](measurements.md) when the tools and evidence are available within scope.

When checking entry and the route to the main action, use [SCREEN-01](screen.md#screen-01--hierarchy-and-composition) to check whether the first viewport makes the outcome clear and secondary destinations support the current task.

### UX-01 — Discover the task and enter it

- **When** — Users must reach a task from a landing screen, list, notification, or other likely entry point.
- **Avoid** — Hiding a task under an unrelated category or internal team name, sending users to a dead end, or losing their intent after sign-in. Avoid actions that promise a result but send users back through content they already saw. Avoid links that land at the wrong section or leave the promised content hidden or covered.
- **Do** — Group destinations by the tasks and objects users look for. Use names that make adjacent destinations easy to tell apart and keep equivalent destinations named consistently. When audiences or roles have different tasks, make each relevant route easy to find using familiar labels and context. Keep shared navigation predictable. Enforce permissions at the destination and keep restricted content out of unauthorized views. Take users directly to the promised result, object, step, or section. For example, open the Export permissions section from an “Export permissions” link. Reveal the relevant content and position it clear of sticky headers or other persistent controls. Explain prerequisites and return users to the intended task once they meet them. Apply UX-05 if the result arrives later.
- **Verify** — Follow each entry point and compare its label with the actual destination. Check that the route delivers the promised result without requiring users to revisit the same content. After content loads, confirm that the promised section or object is visible and usable without extra scrolling or searching. Check supported layouts where sticky controls may cover the target. Reach the same task through two supported routes, such as a list and a notification. Check the selected object and return after any prerequisite. Use available research to check whether the categories match how users look for the task. Test the available paths for representative audiences and roles, including direct links to restricted destinations with an unauthorized test account when in scope.

### UX-02 — Decision context before commitment

- **When** — Users need material information to judge whether a choice suits their needs or to understand what will happen when they commit.
- **Avoid** — Revealing a material condition after commitment or making users search other screens or open optional details to find it. Avoid identical labels for options with different outcomes and stale selections in the final action.
- **Do** — Summarize the facts that could change the decision next to the choice, where users first evaluate it. Examples include fit or ingredients for a product, a plan's monthly export limit, or who gains access when sharing a folder. If a fact depends on an input, show it as soon as that input resolves it and before commitment. Place information beside the object it describes when that removes a lookup. For example, place a location with the map it names and keep the location available as readable text if the map is unavailable. Use UX-14 for supporting detail such as a full permissions matrix. Show the consequence next to the choice and let users revise it before it takes effect. Keep the current selection, review summary, and final action in agreement with what the system will apply. For purchases, include the selected product, variant, quantity, and add-ons. Keep any amount on the final action in agreement with the summary total and apply CHECKOUT-01 to pricing. Apply the same check to message recipients, selected records in a bulk action, or the scope of a settings change. Use [PROMO-01](commerce.md#promo-01--consistent-conditions-and-numeric-promises) for conditional benefits or limits that affect the choice.
- **Verify** — Identify the facts users need at each decision point to accept, compare, or rule out a representative choice. Check that users can see their summary in context without searching another screen. Confirm the summary matches the current option and any supporting detail. Check that a reader can identify which object each adjacent label, value, or action belongs to after reflow or media failure. Change and remove selections, including choices affected by an earlier change. Follow each case through review. Compare the latest choices, summary, and final action with the actual outcome in an authorized test. For checkout, compare the order contents and amount with the selections and displayed total.

### UX-03 — Reduce steps and memory demands

- **When** — A task spans steps or screens, or users return to do it regularly.
- **Avoid** — Asking users to make choices that do not affect the result, repeating a prior choice, or forcing a separate visit for an in-context action. Avoid asking users to remember details from another screen to decide.
- **Do** — Merge or skip redundant steps when the product has enough context. Keep the current object, prior choices, and decision criteria available where users need them. Put first-use guidance at the step it explains and make it easy to revisit. Give returning users a direct route to frequent work without repeating optional setup. Preserve required decisions, checks, and recovery points. Let users correct missing details during review and return directly to review.
- **Verify** — Run the same task on first use and again with setup complete. Check that users can find guidance, make decisions without recalling earlier details, and reach the same result. Confirm that the repeat path keeps required review and correction available.

### UX-04 — Keep progress through back and resume

- **When** — Users may go back, revisit a detail, refresh, resume a multi-step task, or continue while the layout changes.
- **Avoid** — Resetting unrelated input, changing the active object or step during reflow, or leaving users unsure which work was saved.
- **Do** — Restore filters, sort, active tab and reading position per history entry when relevant. Anchor a returning list to the prior item after content loads, clear of sticky headers. If it disappeared, show the nearest useful context. When users open supporting details, such as reviews, specifications, or permissions, keep a clear route back to the main action with valid selections and parameters intact. Preserve valid entries within the supported session or draft scope. If a choice becomes invalid while away, explain what changed and ask users to confirm or revise the affected choice before committing. Carry inputs, selections, the active object, and the current step across window resizing, orientation changes, and switches between single-pane and split layouts. When an earlier answer invalidates later data, show what must be entered again. Make it clear when draft and committed states differ.
  - **Reflow while editing** — Keep the active editor, draft, caret or text selection, and nearby reading position through reflow. In a single-pane fallback, keep the unfinished step in view and provide a way back to its related content.
- **Verify** — Enter data, go back, change an earlier answer, then continue. Open supporting detail from a task with pending choices. Return through the interface and platform Back where supported. Check the active step, fields, selections, route to the main action, and saved status. Repeat with an option that becomes unavailable if supported. If resuming is supported, test that path. Start a draft reply and select part of its text. Resize, rotate, or fold and unfold where supported, with the software keyboard open where relevant. Check the active item, draft, text selection, focus, and reading position in both directions. Continue typing and check that input goes to the same draft.

### UX-05 — Recognize completion and the next step

- **When** — A journey ends in a result, a handoff, or work that finishes later.
- **Avoid** — Treating acknowledgment or a queued request as completion, promising a result the user cannot obtain, or leaving users unable to find it again.
- **Do** — Align the promise at entry and commitment with what the journey delivers. Apply UX-02 to any material limits. State what happened, what remains pending, and where to find the result or status. Confirm the affected item when it helps users identify it. Offer the next useful action if one follows from the task.
  - **Animated confirmation** — After success is confirmed, a circle can close and then draw a checkmark. Show the result text and next action as soon as they are available. Use a static confirmation with reduced motion.
- **Verify** — Follow the promise from the entry and action label to the pending and confirmed outcomes. Check it against the actual result, including its scope and any remaining steps. Find the result again through the stated route. If confirmation animates, delay or reject the operation and check that success appears only after confirmation. Start the next action during a successful animation and repeat with reduced motion.

### UX-06 — Recover from a failed or uncertain outcome

- **When** — A slow, failed, or interrupted step leaves work unfinished or its outcome uncertain.
- **Avoid** — Resetting valid progress, inviting a retry that may repeat a completed action, or silently overwriting a conflicting edit.
- **Do** — Keep working sections available when one panel fails. Distinguish pending work, partial or offline results, and a confirmed empty result. Show what is retained locally and what still needs syncing. Identify the affected step and offer recovery suited to the cause. While the action is pending, keep repeated activation from creating duplicate outcomes. If confirmation is lost, let users check the result before retrying. For an expired session, retain valid work within the allowed draft scope and return users to the same step after sign-in. If edits conflict, give users a route to resolve the conflict and finish the task. Apply SAVE-01 when edits save automatically.
- **Verify** — Use a test environment to delay a response and activate twice. Disconnect and reconnect, expire the session mid-task, and edit the same item in two sessions where applicable. Test failure before the action takes effect and lost confirmation after it takes effect. Check that recovery preserves valid work and the intended step, and that saved results contain no duplicates or silent overwrites.

### UX-07 — Provide a viable alternate path

- **When** — A missing page, stale link, unmet prerequisite, permission, device, or access constraint makes the main route unavailable.
- **Avoid** — Dead ends, impossible instructions, or showing an alternate route that cannot achieve the stated goal.
- **Do** — Explain the relevant constraint and offer an available equivalent route where the product supports one. If the task requires a handoff, identify who can act and what context they need. Preserve the user’s place when they return. For a page users can no longer reach, explain that it is unavailable. Offer the closest valid parent view, scoped search, or a return to where the user came from when that route is known and safe. Preserve legitimate query or task context and keep the cause and recovery in view.
- **Verify** — Try the task without the prerequisite. Follow an invalid or stale deep link in a test environment. Check the explanation, keyboard reachability, and whether the recovery action helps resume the original task. Follow the offered route or handoff and check whether it meets the goal or gives an accurate next step.

### UX-08 — Informed consent and exit

- **When** — A flow offers an optional addition, charge, tracking, enrollment, renewal or cancellation.
- **Avoid** — Preselected extras, guilt-based refusal labels, false scarcity, resetting countdowns or a cancellation loop that sends users back to the offer.
- **Do** — Make acceptance and refusal understandable and reachable. State optional costs before selection. When an extra supports the current task, let users choose a compatible option or variant in context and continue with their work intact. Examples include adding a compatible accessory at checkout or selecting an optional tool during workspace setup. State what opting in changes and let users remove the extra before commitment or undo it when reversible. Apply UX-16 if the interface suggests which extra to choose. Tie urgency and comparison prices to verifiable conditions. Provide a discoverable exit, explain any remaining term and confirm when the change takes effect.
- **Verify** — Skip, accept, and remove a representative extra. Check compatibility, selected variant, and any change to scope or total. Confirm users can continue the main task with prior choices intact in each case. Revisit a time-limited offer after its deadline. Walk through cancellation on a test account, checking the effective date and subsequent status.

### UX-09 — Complete the journey with accessibility settings and tools

- **When** — Users complete a task with a keyboard, a screen reader, browser zoom, or enlarged system text.
- **Avoid** — Making an essential step depend on a pointer or gesture, conveying an error or result only visually, or cutting off actions when content reflows.
- **Do** — Keep every essential action and recovery step reachable in a logical order. Follow each platform's navigation and control conventions while preserving access to the same result. Expose meaningful names, instructions, states, and outcome updates to assistive technology. Keep required content readable and actions reachable as layout and navigation adapt. Apply SCREEN-12 to focus and SCREEN-02 to reflow.
- **Verify** — Complete the task from entry to confirmed outcome with keyboard alone where supported. Repeat with a screen reader using the platform's gestures or commands. Repeat at increased browser zoom or system text size on supported layouts. Include a correction or recovery step. Check that users can identify the current step, reach the next action, and recognize the result.

### UX-10 — Give each task a clear scroll path

- **When** — A page, panel, or overlay contains a scrolling region.
- **Avoid** — Same-direction nested scrolling that traps movement, unexpectedly transfers it to an ancestor, or hides which region contains the remaining content.
- **Do** — Use one primary scroll area for the task where practical. Give an independent region its own scroll when it holds distinct content users need to navigate separately, such as a comparison grid or long detail pane. Make its boundary and remaining content apparent. Keep its start, end, and actions reachable with supported inputs. Apply SCREEN-12 to visible focus.
- **Verify** — Scroll the populated region and its surrounding view using supported pointer, touch, and keyboard inputs. Move through both ends of the region. Check whether movement, focus, and access to actions remain predictable at constrained sizes.

### UX-11 — Leave room for one meaningful record and its actions

- **When** — A list, panel, or overlay has a constrained scroll area.
- **Avoid** — Leaving so little usable height that users must scroll within an ordinary record to understand it or reach its task actions.
- **Do** — Size the region so at least one representative record and its relevant actions can fit together in its usable viewport. Account for sticky bars, safe areas, and the software keyboard when relevant. Move chrome, give the region more room, or change the layout if needed. Long content such as a document, transcript, or unusually long record can scroll. Keep its identity and task actions accessible and provide enough reading space for the content.
- **Verify** — In the smallest relevant supported layout, measure the usable height after fixed or overlapping elements, then compare it with a representative record and its actions. Confirm both are visible and usable together at a normal scroll position. For unusually long content, verify continuous reading and a reliable route to its actions.

### UX-12 — Recheck layout after expansion

- **When** — An accordion, details row, inline editor, validation summary, or error list can expand.
- **Avoid** — Judging fit from the collapsed state alone. Watch for clipped expanded content, new scroll traps, controls pushed out of reach, and loss of focus.
- **Do** — Let expanded content use the available space and reflow. Keep the trigger, relevant actions, and a predictable route back to the surrounding task. Apply UX-10 and UX-11 when expansion introduces or shrinks a scroll region. Use UX-14 when the detail needs its own surface. For inline editing, keep the original record identifiable and give save and cancel distinct controls. Cancel restores the original value and returns focus to the edit trigger or its logical replacement. If collapse would discard a draft, apply the product’s unsaved-change behavior. On failure, keep editable values and reveal the correction in the same context.
- **Verify** — Open and close each relevant state using representative content. Expand a populated error list where safely available, follow an error to its field if supported, and check access to the error text and actions. Compare scroll behavior, focus, and available space across collapsed and expanded states at constrained sizes. In an inline editor, edit and cancel, then reopen, fail validation, correct the value, and save. Check that the right record remains in view and focus returns predictably.

### UX-13 — Match density to the space allotted

- **When** — Repeated records and controls share limited space with navigation, filters, headers, or side panes.
- **Avoid** — Compressing labels or targets to fit unused chrome, or using large fixed gaps and headers that leave too little room for the work.
- **Do** — Give the task content enough space to scan and operate. Reallocate space from secondary interface elements, adjust spacing and layout, or move secondary controls to an accessible location. Use SCREEN-02 for spacing and responsive layout. Keep essential labels and actions readable and reachable.
- **Verify** — Compare representative populated states across relevant sizes and enlarged text. Check how much space the task gets after headers, navigation, or side panes. Inspect clipped or wrapped content, adjacent targets, and the number of records users can scan. Use UX-11 to test the minimum usable record area.

### UX-14 — Use progressive disclosure for substantial detail

- **When** — A secondary detail, exception list, or edit needs enough space or sustained attention to interrupt the parent task.
- **Avoid** — Packing a long or complex detail into a small inline expansion or nested scrolling area. Keep information needed for the immediate decision visible.
- **Do** — Show the identity, summary, and relevant action in the parent view. Keep brief supporting details inline when they fit. Use a dedicated detail view, pane, or dialog when users need more room or a distinct interaction. Give the detail a clear entry and return path. Apply UX-04 and SCREEN-08 to preserve the parent context and restore focus.
- **Verify** — Start from a populated parent view, identify what can be decided there, and open representative long detail. Complete the safe portion of the detail task and return. Check the active item, filters, reading position, and focus as applicable.

### UX-15 — Relevant social proof at the decision

- **When** — An authentic experience from comparable users can answer a question that matters to the current decision.
- **Avoid** — Fabricated or misleading endorsements, examples unrelated to the current choice, and proof that delays or crowds out the main action.
- **Do** — Place credible evidence near the decision it informs when such evidence is available. For example, use customer reviews or photos to clarify how a product fits or looks. Use a case example to show how a comparable team uses a service. Make the source and relevant context clear, including which item, audience, or conditions the evidence applies to. Let users consult more detail without interrupting the task, using UX-04 and UX-14 where relevant.
- **Verify** — Identify the decision question the evidence answers. Check the match between the example, its support, and the current choice. Check that users can discover it when needed and complete the task when proof is missing or skipped.

### UX-16 — Recommendations that fit the current task

- **When** — The interface suggests an option, resource, or next action to help with the current task.
- **Avoid** — Generic or stale suggestions that conflict with the current goal, selection, or permissions. Avoid filling a slot when no suitable suggestion is available.
- **Do** — Use the context that actually affects suitability, such as the current role, object, or variant. For example, suggest an accessible template for the current project or a compatible accessory for the selected model. Reevaluate the options when that context changes and withdraw suggestions that no longer fit. Keep the normal route to the task available. Apply UX-08 when accepting a suggestion adds an optional item or changes the user's commitments.
- **Verify** — Compare suggestions across relevant roles, objects, or variants. Change context with suggestions visible and include a case with no eligible options. Check that outdated suggestions disappear or update, and that users can proceed without choosing one.
