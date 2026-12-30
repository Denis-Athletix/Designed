# Designed review passes

## Preflight

1. Identify the requested screen or journey, the [product context](../SKILL.md#establish-product-context), the platform and evidence available, and the review mode. Run [Platform Detection](platforms.md#platform-detection). Record authorized access, target sizes and any limits.
2. Scan the supplied views, available states, or authorized discovery sources. List actual components, workflows and states before selecting rules. Keep an in-scope item whose evidence is missing in the inventory.
3. Use the catalog and [adaptive guidance](adaptive-guidance.md) to locate candidate rule blocks. Check their **When** fields. Follow cross-references only when their conditions apply. Add checks for in-scope patterns or task needs that the initial inventory missed.
4. Identify the task steps needed to reach, complete and recover from the outcome. Note consequential decisions and available recovery. For discoverability or recovery that depends on finding a route without a script, consider a [persona journey](persona-journeys.md) with the approved test environment. Use [task scenarios](#task-scenarios) to select relevant states and rank findings.

| Pattern | Load |
|---|---|
| Screen composition, readability, responsive layout and consistency | [Screen review](screen.md), by heading. Start with SCREEN-01 and SCREEN-02 for composition. Use SCREEN-13 to compare peers. |
| Journey, recovery, task-level accessibility or scroll | [User journeys](ux.md), by heading. Trace the task with UX-01 through UX-08 as applicable. Use UX-09 for accessibility and UX-10 through UX-14 for task layout and disclosure. |
| Plans and subscription terms | [Pricing](rules.md#pricing-section), [plan card](rules.md#individual-pricing-card), [billing](commerce.md#checkout-and-billing) |
| Sign-in, registration, age or one-time code | [Sign-in](rules.md#sign-in), [registration](rules.md#registration-and-button-feedback), [age](rules.md#age-input), [verification code](rules.md#sms-verification-code-entry) |
| Metrics, charts, overview or activity | [Dashboard metrics](rules.md#dashboard-metrics), [overview](rules.md#dashboard-overview), ACTIVITY-01. Use [DASH-09](rules.md#dash-09--distinguish-available-cash-from-debt) when available cash and borrowing could be confused. |
| Top-level navigation, sidebar or shell | [Primary navigation](rules.md#primary-navigation), [sidebar](rules.md#sidebar-navigation), [platform conventions](platforms.md). Use NAV-02 when wide layouts can expose primary destinations. |
| Page footer | [NAV-04](rules.md#nav-04--footer-contact-and-next-action) for contact and next actions. |
| Missing page or unavailable route | [ERROR-01](rules.md#error-01--recover-from-a-missing-page) for recovery from a missing page. |
| Tabs, tree, pagination, filters or search | [Navigation within a view](controls.md#navigation-within-a-view), SEARCH-01, SEARCH-02 |
| Menus, commands, tooltips or shortcuts | [Menus and commands](controls.md#menus-and-commands) |
| Fields, inputs, validation, choices or buttons | [Form controls](rules.md#form-controls), BUTTON-01, BUTTON-02 |
| Tables, selection or bulk actions | [Tables and checkbox lists](rules.md#tables-and-checkbox-lists), [multi-record editing](rules.md#multi-record-editing) |
| Editing, settings, draft or clipboard | [Editing and persistence](controls.md#editing-and-persistence) |
| Hover, swipe, drag, resize or pull to refresh | [Pointer and touch interactions](controls.md#pointer-and-touch-interactions), SCREEN-08 when animated, TOUCH-01 |
| Scroll-linked motion, morphing navigation, shared elements or stacked cards or animated carousels | [Motion Design](motion.md). Use SCREEN-08 and the applicable MOTION-01, MOTION-02, MOTION-03 or MOTION-04. Pass the detected pattern to [adaptive guidance](adaptive-guidance.md). |
| Loading, feedback, dialogs, empty states or destructive actions | [Loading and response](rules.md#loading-and-response), [first use and interruptions](workflows.md#first-use-and-interruptions), EMPTY-01, CONFIRM-01, UNDO-01 |
| Cards, galleries, maps, badges, avatars or ratings | [Cards and galleries](rules.md#cards-and-galleries), [recognition and discovery](rules.md#recognition-and-discovery) |
| Date entry or selection, calendars or flight search | DATE-01, [day and week calendars](rules.md#day-and-week-calendars), FLIGHT-01 |
| Files, collaboration, onboarding or messaging | [Files and collaboration](workflows.md#files-and-collaboration), ONBOARD-01, [messaging and live status](workflows.md#messaging-and-live-status) |
| Product discovery, offers, cart, checkout or payment | [Commerce](commerce.md), by task section. |
| Optional reward or discount offered with sign-up or checkout | [PROMO-02](commerce.md#promo-02--optional-rewards-and-signup-offers) |
| Playback, audio, transcripts or image zoom | [Media and playback](media.md), by heading. Use GALLERY-01 for carousel rotation and item selection. |
| Color, depth or shared design assets | [Color and surfaces](rules.md#color-and-surfaces), [Design Systems](design-systems.md) for shared tokens, variants or handoff |
| State transitions, stress or measurements | [State Coverage Audit](states.md), [Measurements](measurements.md) and the matched rules. Start stress checks at UX-06 and SCREEN-02. |
| Visual patterns that may compete with the task | [Anti-Slop](anti-slop.md), by checklist item and mapped rule |
| A task suggests a needed capability or element that is absent from the available view | [Missing capabilities and elements](#missing-capabilities-and-elements), then the canonical rule for the task or failure |

### Component triggers

For each match in the scoped inventory, name the condition to check and the evidence needed. The checks below route to the canonical rules. Use the applicable pass and preserve check outcomes even when only one layer can be verified.

| Trigger | UI check | UX check |
|---|---|---|
| An input accepts or restores a value | Compare the empty and populated field. Check that the label stays visible and associated when filled, autofilled or invalid (FORM-02). | Complete and correct the field. Check whether users can identify the filled field and recover from an invalid value (FORM-02, VALIDATE-01). |
| A populated picker has many entries or unfamiliar choices | Open the picker at the target size. Check visible lookup cues, option readability and the current selection where applicable (CHOICE-02, PICKER-01). | Try to find a known entry beyond the first visible options. Check whether lookup, type-ahead or direct entry is available and suitable for the task. Verify the committed value and reopen the picker (CHOICE-02, PICKER-01). |
| A date picker covers years or users know a date far from the opening view | Check whether a year jump or direct entry is apparent where needed (DATE-01). | Reach a distant date through the normal path. Check the effort, selected value and any available alternatives (DATE-01). |
| A set summary accompanies an action that depends on the selected values or records | Check that names or distinguishing details are visible or that a clear control reveals them. Confirm the count describes the same set (CHOICE-02, PICKER-01, BULK-01). | Select records or values across filters or pages as supported. Check that users can see which items the action would affect. Remove one and confirm the change before commitment (UX-02, BULK-01). |
| An action takes noticeable time or has multiple stages | Inspect pending and terminal states. Check that status, progress and available controls are readable and distinct (LOAD-02, LOAD-03, FEEDBACK-01). | Follow activation through success and supported delay, failure or interruption. Check acknowledgment, honest progress, retry or cancel where supported, retained work and the final outcome (LOAD-02, LOAD-03, UX-04, UX-06). |
| A screen, form, or dialog presents competing actions | Compare the intended primary action with its strongest competitor in the same state. Include shortcuts and destructive actions beside common targets. Check labels, emphasis, spacing and state cues (SCREEN-01, SCREEN-05, BUTTON-02). | Follow the normal action and relevant alternate or exit paths. Check whether users can distinguish their outcomes, especially if one commits or discards work. Verify any affected safeguards in a safe state (UX-02, UX-08, DIALOG-01, CONFIRM-01). |
| A primary action appears unavailable | Check for a visible reason and a next step near the action or the relevant input (BUTTON-01). | Identify the actual prerequisite in a working view. Satisfy it and check that the action becomes available and communicates what happens next (BUTTON-01, VALIDATE-01). |
| Persistent navigation shows peer destinations or a compact mode | Check that the current location has a visible cue distinct from hover, focus and unrelated emphasis. Check whether users can distinguish unfamiliar icon destinations. Compare expanded and compact states where present (NAV-02, NAV-03, SCREEN-04). | Enter a destination directly and switch destinations. Check whether the visible and exposed selection tracks the actual location and whether important destinations remain identifiable and reachable (NAV-02, NAV-03, UX-09). |
| Motion changes content position, navigation shape, or visual continuity between views | Inspect the start, change and settled states. Check that the main content, current state and controls stay identifiable (SCREEN-08, [Motion Design](motion.md)). | Exercise the trigger, interruption and repeat actions where applicable. Compare the normal and reduced-motion paths for reachable controls, focus and the same task outcome. Mark behavior unverified when runtime evidence is missing. |
| Color signals selection, status, action priority or data meaning | Check contrast in the actual state. Compare equivalent roles and competing accents. Verify that a cue beyond color conveys required state or meaning (COLOR-01, SCREEN-04, SCREEN-13). | Follow the decision or action that depends on the cue. Check whether users can distinguish the relevant states and outcomes with supported accessibility settings or input methods (SCREEN-04, UX-09). |

### Missing capabilities and elements

Review what users need at each in-scope step, including when that support is absent from the component inventory. For example, a picker may need lookup, a filled field may need a persistent label, and a blocked task may need recovery. Use the actual task and the rule's conditions to decide whether each capability matters.

1. Identify the user, step and outcome at risk. Establish the need from the brief, an observed task, or another specific product cue. Record a missing product fact as a condition. Account for role, permissions, content volume and task frequency where they affect the need.
2. Follow the normal path in the applicable state. Check plausible alternatives such as menus, another workflow step, type-ahead, direct entry or supported input methods. Record where you looked, the result and which routes or states were unavailable. If an existing route satisfies the need, record the evidence. If the route exists but users cannot reasonably find or use it at the step, report that barrier.
3. Limit an absence claim to the view, role, state and routes inspected. A screenshot can show that a visible label or cue is missing under its captured conditions. A claim that the capability is unavailable across a task requires evidence from the relevant path and alternatives. Keep a specific, consequential risk conditional when the need or availability remains unresolved. Preserve a visible, actionable gap in the captured state when the task and evidence establish the need for the cue there. Record the availability of an alternate route and the underlying behavior as separate tests. Prioritize an unclear link cue, ambiguous status ownership or unreadable chart encoding over unrelated runtime conjecture when each affects the current task. Mark the corresponding check **Unverified** and name the test. If there is no task need or concrete cue, leave the feature suggestion out.

For a captured list with only a few visible options, check whether users must find a known value in a much larger set and whether type-ahead or another suitable path already works. If the screenshot leaves those facts open, report a lookup risk only when the task context makes it consequential. Recommend adding lookup if real data and the entry path confirm the need and gap. Verify that a user can find, commit and reopen a known value beyond the first visible options (CHOICE-02, PICKER-01).

## Component evidence

For each reviewed component, keep three labeled records in the audit notes and the complete report. Identify the component, location and inspected states. Reuse the records in findings or link to them from the component summary. Keep components with no findings in the summary.

| Record | What to write |
|---|---|
| **Visible defect** | Describe the visible problem, rule, state and evidence locator. Use **None observed** for inspected states with no visible defect. Use **Unclear** and name the missing view, state or measurement when the evidence cannot support a verdict. Qualify each state independently when evidence differs. |
| **Potential risk** | Name the visible cue or other evidence, the condition that could make it matter, and the possible task consequence. If proposing a change, give a concrete fix for the observed cause or cue and state when the fix would be warranted. Use **None identified** when the evidence yields no specific risk. |
| **Runtime verification** | Specify the starting state, action or input, and expected result. Use **Passed** or **Failed** only when the test outcome was observed and cite that evidence. Use **Unverified** with the test and blocker when the behavior could not be checked. For components with no relevant in-scope runtime check, state why. |

A screenshot or source clue can inform a runtime check. A runtime verdict requires evidence of the relevant behavior under the stated conditions. Keep a confirmed visible defect when runtime verification is **Unverified**, and qualify the downstream effect as potential until supported. Carry confirmed visible and task defects into the findings. Keep conditional risks outside the numbered findings until evidence supports the relevant effect. Follow [Reconcile](#reconcile) for dispositions.

## Significant UX risks

Put this section directly after **Platform coverage**, before confirmed findings, when the review retains a significant UX risk. A concrete cue must support a credible consequence such as a blocked task, consequential mistake, lost work, costly recovery or material repeated friction. State the product condition that must hold for the consequence to matter. Keep lower-impact or unsupported hypotheses in the check notes with their disposition. Ask what the user would decide or do differently if the risk were confirmed. Give priority to risks supported by the current task, visible state and a material consequence. Treat imagined feature behavior, policy, or edge cases as check notes unless a specific cue makes the consequence credible. When UX is in scope and there are no retained significant risks, state whether the reviewed evidence yielded none or did not support an assessment.

For each risk, give the screen or task step, the cue and evidence locator, and the potential user consequence. Name the missing fact and how to check it. Propose a change to the suspected cause only if the named condition is confirmed. Specify the starting state, action and result that would verify the change. If an authorized merge depends on this verification, give the exact checks and report their status. Keep the merge pending while a required check fails or remains unverified.

Keep risk headings unnumbered and link them to related confirmed findings. Carry each significant risk into the user-facing summary with its condition and next check. Keep the underlying evidence and proposed fix in the full section when the summary links to a complete report.

## UI

Inspect the whole render, then its components. Derive the visual direction from the brief, product materials or related screens. Label provisional conclusions. Identify the task-defining information or action and what pulls attention away from it. Check the full viewport for competing controls, imagery, navigation, status cues and color surfaces. Identify the effect on scanning, interpretation or selection. Follow the reading order through the action and result. Inspect grouping, type and controls at in-scope sizes and states. Compare equivalent elements for consistency. Use SCREEN-01 and SCREEN-02 for composition, SCREEN-07 for product cues, and SCREEN-13 for comparisons. Use SCREEN-08 when motion is in scope. Apply the relevant [Motion Design](motion.md) rules to the rendered transition and reduced-motion state.

Name visible choices that support the task or the intended visual character and explain why. Tie visual critique to a specific contrast, scale, placement, grouping or state cue and its observed effect. If the cause is competition, compare the strongest cues in context. For example, assess saturated backgrounds and chips beside the content they frame. Choose the smallest [visual change level](../SKILL.md#visual-change-level) that addresses the cause. Mark a proposed direction as provisional when the brief or comparable screens leave the design intent uncertain.

Apply the UI column in [Component triggers](#component-triggers) to each applicable state. Compare the component against its peers and expected role in the task. Assess the effect on reading, decision or action from the render. Record the result under **Visible defect** in [Component evidence](#component-evidence).

For a proposed After view, inspect its render at delivery size. Check graphic anchors and label and action baselines with SCREEN-02 and chart fidelity with DASH-08. Preserve typefaces when the brief and legibility support their use (SCREEN-03). Use the applicable Anti-Slop items to check redundant separators, frames and metadata. Compare the proposal with the original for missing navigation, actions or recovery using SCREEN-05 and UX-06. Track checks that need a working interface as **Unverified** until tested.

## UX

Start at the user's normal entry and trace decisions, actions, results and recovery. Use [User journeys](ux.md) and the selected pattern rules. Exercise applicable [states and transitions](states.md) within the requested depth and authorization. Observe the trigger and outcome for each behavior checked. Use rendered evidence for visible cues and a working surface for behavior. Mark missing behavior evidence **Unverified**. For in-scope overflow, follow the [web measurement procedure](measurements.md#rendered-web-page) where supported.

At commitment, inventory the facts users need for the decision and compare them with what the view provides (UX-02). Check for [missing capabilities and elements](#missing-capabilities-and-elements) at consequential steps, even when the screen has no component for them. Look for a route the current design already provides and record any remaining gap.

Assess the effort of each decision in context. Identify which information users must compare together, which facts they must recall from another view and which choices they can defer. Through grouping, position, labels and [progressive disclosure](ux.md#ux-14--use-progressive-disclosure-for-substantial-detail), keep the next decision and its prerequisites apparent. Check whether the design adds avoidable searching or recall. Use a concrete cue and task consequence to judge the burden. Option count alone gives only a reason to inspect the choice.

Apply the UX column in [Component triggers](#component-triggers) at the relevant step. Record where the issue blocks, delays or misdirects a task, what recovery remains and when the issue recurs. For accessibility, check the affected path through the outcome using supported inputs and settings when evidence permits. A barrier for that path matters even when the default path works.

### Task scenarios

Use documented roles, research and supported inputs to choose scenarios that exercise different needs. Pick the smallest set that can change the review conclusion at the requested depth. Examples include a first-time user identifying the next step, a frequent user repeating a known action, a keyboard or assistive technology user reaching the result, and a mobile user resuming after interruption. Use specific product roles and permissions when they change what users can see or do.

For each selected scenario, name the goal, starting state and constraint. Walk the task through the affected decision, outcome and recovery where evidence permits. Record the exact step and evidence for any barrier. Treat scenarios based on limited context as assumptions. Claims about what users will feel or do require [research evidence](research.md#evidence-and-report-status).

## Anti-Slop

Check the rendered evidence against [Anti-Slop](anti-slop.md) as a distinct pass. For each applicable item, identify the pattern, what it serves and its effect on the task or product identity. Check exceptions and compare relevant peers, sizes or states. Use the checklist ID for coverage and the mapped canonical rule for findings. Link a repeated observation to the same underlying finding.

## Independent review

Use a fresh reviewer when authorized and available. Give them the scope, access limits and original evidence or discovery sources first. Withhold the primary inventory, plan, findings and verdicts until the reviewer records their own candidates and evidence. Then share the primary work. Ask the reviewer to find missed checks or states, unsupported passes and potential false positives. For disputed findings, compare the exact condition with the rule trigger, any exception and the observed impact.

If no fresh reviewer can participate, recheck the evidence in a separate self-review and identify it as such. Record independent review as **Unverified** with the reason. A self-review can improve findings and leaves the independent review requirement open for deep audits.

## Product designer review

Use a separate reviewer when authorized and available. Give this reviewer the agreed scope, task or brief, relevant user and product context, access limits and original evidence. Use a fresh context that cannot see the primary or independent reviewer inventories, check plans, findings, verdicts or recommendations. Record this reviewer's own candidates and evidence before comparison.

Ask the reviewer to walk the product as a user with a goal. Have them identify consequential decisions, friction, missing support, recovery paths and interactions worth preserving. Ask them to test their own assumptions against existing routes and supported states. For each candidate, capture the task step, evidence, possible consequence, context still needed, smallest proposed change and a way to verify it. Respect focused scopes and use [Missing capabilities and elements](#missing-capabilities-and-elements) for claims of absence. Match applicable rule IDs during reconciliation.

If a separate reviewer cannot participate, take a distinct product designer self-review and record the access or tool limit. Mark the independent product designer review **Unverified**. Name the evidence each reviewer actually inspected and the candidates or coverage that changed after comparison.

### Heuristic scores on request

Use a diagnostic scorecard only when requested. Define the scope up front. Use the review evidence to assess these questions where relevant.

| Heuristic | Evidence to inspect |
|---|---|
| System status | Feedback, current location and outcome at expected points. |
| Users' language and conventions | Terms, order and controls that match the task and platform. |
| Control and freedom | Findable exits, cancellation, editing and recovery where users need them. |
| Consistency | Equivalent labels, controls and states across comparable views. |
| Error prevention | Visible constraints and safeguards at consequential steps. |
| Recognition | Choices and their context visible where users need to decide. |
| Efficiency | Suitable routes for novice and repeated use. |
| Visual clarity | Grouping and hierarchy that support the current task. |
| Error recovery | Feedback that identifies the problem, retains work and guides correction. |
| Help in context | Relevant guidance users can find at the step where they need it. |

| Score | Anchor for the inspected scope |
|---|---|
| 0 | Direct evidence shows a core task fails on this heuristic with no viable recovery. |
| 1 | A material gap disrupts the core task and users can continue only through a burdensome path. |
| 2 | The usual path works, with evidenced confusion, delay or rework at a relevant step or state. |
| 3 | Relevant checked paths work with only minor, localized friction. |
| 4 | The expected cues or behavior work across the representative applicable states checked, with no issue observed. |

Give each score a task step, state and evidence locator, with a short rationale and any remaining limits. Use **Unverified** when the required state or behavior cannot be assessed. Use **Not applicable** only with a reason tied to the task. If a total is requested, sum only scored rows and give the denominator as four points per scored row. Report the count scored out of ten and list the gaps. Do not treat scores as finding severity, usability research, release readiness or verification of untested states.

## Reconcile

Record a result for each applicable check with its screen or step, rule or checklist ID, tested condition and evidence locator. Use **Passed** when the observation confirms the expected result, **Failed** when it confirms a violation, and **Unverified** when the evidence cannot determine the result. Give the missing evidence or access for an unverified check. Record a specific reason for an inapplicable check when the plan requires an entry. In [structured audit coverage](audit.md), map these to `checked`, `issue`, `unverified` and `na`, respectively.

1. Before making disposition decisions, save the candidates from the guided, independent and product designer reviews in a separate JSON file. Include omissions discovered during review. Assign each candidate a stable ID and keep the original evidence and cause. Test new candidates where the available evidence permits.
2. Keep a confirmed defect unless specific counterevidence overturns it. Match the counterevidence to the original state, trigger and rule. Record the evidence locator and explain how it disproves the observation or establishes a rule exception. Reviewer disagreement, an untested condition and a passing result in a different state leave the confirmed defect in the report. Qualify any uncertain impact or scope.
3. Keep a consequential recommendation conditional when its applicability depends on missing product context or untested behavior. Name the missing fact, how to check it and the condition under which the change would help. Report it under [Significant UX risks](#significant-ux-risks). Keep other hypotheses in check notes and explain why their evidence or consequence does not support retaining them as risks. Keep the original candidate and its disposition in the reconciliation records.
4. For each retained item, explain how the recommendation changes the original cause. Specify a verification check that repeats the triggering condition and checks that cause. When treatments compete, change the rendered relationship and verify which element leads. Keep the defect visible while revising an inadequate proposal. Merge paraphrases only when the evidence supports the same cause, condition and evidence basis. Keep the affected locations, conditions and evidence in the retained item.
5. Check that every reviewed component has all three [Component evidence](#component-evidence) records. Report confirmed visible defects in **UI findings**, supported task effects in **UX findings**, and retained task risks in **Significant UX risks**. Merge duplicate risks only when they share cause and evidence basis. Preserve the consequential conditions, supporting evidence and checks from each. Link a related confirmed finding and risk if both are retained. Keep unresolved checks visible and record which findings or coverage each review changed.
6. Recheck the inventory against the [component triggers](#component-triggers) and canonical rule conditions. Record missing evidence as **Unverified**. Prioritize confirmed findings using the procedure below before ordering the draft.
7. Save the decisions and exact Markdown report draft in an authorized evidence location or a temporary directory. Run the [lost-finding validator](#validate-the-reconciled-report) before delivering the report. Correct validation failures and rerun after edits. Preserve stable candidate IDs in the delivered report. When a summary has a finding limit, include the overflow in the complete report and point to that report from the summary.

### Prioritize confirmed findings

1. Compare all confirmed findings on the same [severity scale](../SKILL.md#severity). Start with the observed impact on reaching, completing or recovering the task. Consider how essential the affected step is, whether users can proceed, and the cost of a workaround or recovery. Consider the credible consequence of a wrong decision, commitment or lost work.
2. Consider exposure and recurrence. Use the evidence to distinguish a default or repeated condition from a rare state or one-time step. Record unknown frequency and avoid inferring usage from the number of screenshots. Assess accessibility impact for users who rely on the affected input or setting. An access barrier on an essential path can warrant the highest severity when no viable recovery exists.
3. Place a hierarchy defect that materially impairs the main scan, decision or action ahead of local polish. Within a severity, place greater task obstruction or consequence first, then higher supported exposure or recurrence. Where impact and exposure are comparable, put the more directly supported effect first. Keep genuinely equal findings at the same priority and use journey order for display. Explain the ordering when adjacent findings are hard to distinguish. Keep hypotheses conditional. Base any confirmed UI finding's severity on its visible effect and supported task effects.
4. Preserve that order within each section and number the displayed UI and UX headings continuously in report order. If the report has both sections and section order would obscure what to address first, add a brief overall priority list referencing their finding numbers in the combined order. Keep that order in any summary. Use rule families, visual prominence and effort to fix as context only.

### Validate the reconciled report

Save the candidate inventory and reconciliation decisions as separate JSON objects with a `findings` array. Use empty arrays when the review identified zero candidates. Preserve the inventory from before disposition decisions so the validator can detect a candidate missing from both the decisions and report.

| File | Fields in each finding |
|---|---|
| Candidate inventory | `id` (letters, digits, hyphens or underscores), `evidence_basis` (`observed_ui`, `observed_ux` or `potential_ux`), `condition`, `rule`, `cause` and `evidence` (nonempty text). Record `identity` or `merge_key` when a shared cause has an explicit identity. See [Review output](screenshot-review.md#review-output). |
| Reconciliation decisions | `id` and `disposition` (`retained`, `rejected`, `merged` or `check_note`). A retained item requires `recommendation`, `addresses_cause` and `verification` (nonempty text). For a `visual-competition` identity, record `visual_hierarchy` in `fix_changes` when the proposal addresses the rendered hierarchy. If no fix does, use `fix_status` of `needs_revision` with `verification` and withhold the proposal. Add `conditional_context` when the recommendation depends on missing context. It is required for `potential_ux`. A rejected item requires `counterevidence` with nonempty `evidence` and `reason`. A merged item requires `merged_into`, the ID of a retained finding with the same evidence basis and cause. A check note applies to `potential_ux` and requires `reason` and `verification`. Omit unused fields or use JSON `null`. |

Within the report, use `## UI findings`, `## UX findings` or `## Significant UX risks` for the matching evidence basis. Write each retained item as a level-three Markdown heading ending with its ID in square brackets. Number the UI and UX finding headings continuously. Leave risk headings unnumbered. Put the evidence, recommendation and verification in the corresponding body. Include any condition on the recommendation there. A merged or rejected ID can appear in explanatory text.

```sh
python3 "/absolute/path/to/designed/scripts/validate-reconciliation.py" candidates.json reconciliation.json report.md
```

A zero exit status confirms that every recorded candidate has a disposition entry and every retained candidate has a heading in the expected section. The validator checks structure and preservation of IDs. The reviewer checks the substance of evidence, counterevidence, causal alignment and conditional recommendations. If the validator cannot run, report reconciliation validation as **Unverified** and state the blocker.
