# State Coverage Audit

Run this procedure for `designed states` and all three [audit modes](audit.md). In Quick, sample the current screen and its primary task. Follow the requested task, platform, and UI or UX scope. Use existing rule IDs for findings.

## Inventory applicable states

Inventory each in-scope component, screen, and task step. Group equivalent instances when they share behavior and presentation. Sample separately when the content, role, or surrounding layout changes the result.

| Where | States to consider |
|---|---|
| Activatable controls | Default, hover, pressed, selected, selected with hover, visible keyboard focus, disabled, read-only, and busy. Check the input methods that apply and sample keyboard focus on selected and unselected controls. Use SCREEN-04 for visible differences. |
| Fields and forms | Empty and untouched, focused while empty, partially filled, valid, invalid on entry or blur, and corrected or cleared. In an authorized test environment, try submitting a blank required field and leaving an optional field blank. Check several simultaneous errors, draft or dirty state, submission pending, success, and rejection. Use [Components](rules.md) for FORM-01, FORM-02, VALIDATE-01, VALIDATE-02, and BUTTON-01. |
| Lists, search, and data views | Populated, first-use empty, filtered to no results, loading, refreshing, stale, partially available, and failed. Include initial load and later updates where applicable. Use EMPTY-01, SEARCH-01, and LOAD-01 through LOAD-03. |
| Disclosure, overlays, and navigation | Closed and open, collapsed and expanded, selected and unselected, nested, dismissed, back, and resumed. Use [Interactive controls](controls.md), UX-04, UX-10 through UX-14, and DIALOG-01. |
| Media and transcripts | Playing, paused, muted, seeking, buffering, interrupted, and fullscreen where supported. Check manual and automatic rotation, transcript updates while reading history, and zoom and reset where relevant. Use [Media & Playback](media.md) and GALLERY-01. |
| Network, access, and shared work | Offline or interrupted, reconnecting, retrying, permission unavailable, session expired, conflict from concurrent updates, and uncertain or duplicate outcomes. Use [User journeys](ux.md) for UX-06, [Workflows](workflows.md) for FEEDBACK-02, and [Commerce](commerce.md) for PAYMENT-02 when relevant. |

Determine applicability from the component's purpose and task conditions. A state can matter even if the product gives users no feedback for it. Record any confirmed omission as a finding under the applicable rule.

## Explore and follow transitions

Use the available browser or app controls to reach safe states directly without waiting for a prompt. Start at a normal task entry. Inspect the default state, then exercise relevant actions such as focus, type, clear, expand, filter, close, and return. Use authorized test accounts, seeded data, fixtures, or existing test controls to reach failures and alternate roles when available. For measurements, use the procedure for the current surface in [Measurements](measurements.md).

When sample records appear in the interface, use SCREEN-07 to check their realism. Use SYSTEM-02 when choosing combinations of reusable component variants and states.

Check side effects before acting. Typing can autosave, expanding can initiate network requests, and retries can duplicate actions. Respect read-only instructions and existing access. Use authorized test controls for offline, error, or conflict conditions. Preserve existing drafts and records. Stop at the final action for a live payment, submission, message, publication, deletion, or other durable change unless authorized for that action. Keep inaccessible states **Unverified** with the reason.

For each material transition, record the starting condition, trigger, visible response, and outcome. Follow failures through safe retry, correction, cancellation, or back navigation. Check the applicable path back to a usable state, including retained input or selection, focus, reading position, and whether users can tell what happened. Use UX-04, UX-05, UX-06, UX-12, and SCREEN-11.

For transitions that affect a shared decision or result, specify what must change together, what must persist, and which old information must disappear. Compare the visible object, controls, scope, values with units, and stored result when applicable. Derive expected values independently from the fixture and the product rule.

| Behavior in scope | Exercise and compare |
|---|---|
| Computed result with reset | Change inputs, save if supported, reset, and enter different inputs. Compare active inputs, dependent totals, units, and feedback at each step. |
| Scoped list or report | Switch scope and return. Compare the heading, underlying records, totals, available actions, and any work saved for that scope. |
| Editing with review | Trigger validation, correct it, review, go back, and apply. Verify the proposed and committed values belong to the active item. Check that stale errors and preview-only values are absent when their mode ends. |

Choose combinations by user impact and how likely the conditions are to occur together. For example, test an expanded list of several errors at a narrow width with long labels or values. Follow the path from opening the list to correcting an error and returning to the list. Check that error text remains readable and users can reach the relevant actions. Prioritize combinations that can hide a required control, lose progress, or obscure the outcome of a consequential action.

## Report coverage

Report a compact **State coverage** matrix apart from the numbered findings. Use separate **UI coverage** and **UX coverage** tables when both are in scope. Include only the applicable table for a scoped review. Group equivalent cases with the same evidence and status. Include unverified material cases and note exclusions where applicability could be unclear.

| Component or task | State, transition, or combination | Status | Evidence or reason | Finding |
|---|---|---|---|---|
| Error summary | Expanded at 320 CSS px with three long errors | Issue | The action clips beyond the panel edge in the rendered test view. | #2 |
| Form recovery | Rejected submission → correction → retry | Unverified | The supplied screenshot shows rejection. No test session is available to exercise retry. | — |
| Static heading | Reconnect after interruption | N/A | The heading has no network-dependent content or behavior. | — |

Use **Checked** when the evidence supports the check and reveals no issue. Use **Issue** for an observed problem and reference its numbered finding. Use **Unverified** for an applicable case with missing evidence, access, tools, or authorization. Use **N/A** when the condition cannot apply to the task or component. Record the source, relevant conditions, and observed result. Static captures and fixture samples can establish what is rendered in the sampled state. UX transition claims require observed interaction in the relevant environment.

## Recheck after fixes

Rerun each affected state and transition from its normal entry through the outcome and relevant recovery or back path. Reuse the original size, content, input method, role, and test conditions as applicable. Repeat the combination that exposed the issue and check adjacent states affected by the fix. Record fresh UI and UX evidence under the original finding number. Mark any incomplete check **Unverified** with its reason.
