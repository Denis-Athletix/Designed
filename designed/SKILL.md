---
name: designed
description: Audits website and app UX and UI, including state coverage, Anti-Slop visual review, accessibility, stress states, and consistency. Proposes changes, implements approved fixes, and verifies findings.
---

# Designed

## Refresh the skill

Before every Designed audit, focused review, or verification, run the bundled updater once. Use the absolute script path relative to the installed copy of this `SKILL.md`, regardless of the target project directory.

```sh
python3 "/absolute/path/to/designed/scripts/update.py"
```

Read the JSON status. On `updated`, re-read the installed `SKILL.md` and use the refreshed references and scripts for the review. Then proceed to Platform Detection without rerunning the update in that invocation. On `current`, proceed directly. On `skipped` or `offline`, or when the host prevents the command from running, briefly report the reason and proceed with the local skill. Honor network and filesystem permissions.

## Platform Detection

Before every Designed audit, focused review, or verification, run [Platform Detection](references/platforms.md#platform-detection). Identify the requested target and its primary runtime. Select the applicable checks before evaluating the interface. Follow explicit platform, evidence, and access constraints.

Start the report with **Platform coverage**. Record what you inspected and which checks remain unverified. Mark coverage **Partial** if an in-scope surface, condition, or layer could not be tested. Browser fallback can support web findings and leaves native coverage unverified.

## Choose a review mode

Treat the phrases below as natural language requests. Follow the specified scope and combine explicit modifiers. Accessibility, stress testing, and consistency can span UX and UI where both affect the selected check. When the scope is open, follow `designed audit`, including its State Coverage Audit and Anti-Slop pass.

| Request | Scope and starting rules |
|---|---|
| `designed quick` | Review the current screen and its primary task. Sample reachable states and run an Anti-Slop pass within this screen. |
| `designed audit` | Review every screen and task in the agreed scope. Trace [User journeys](references/ux.md), inspect [Screens](references/screen.md), and run the full applicable [State Coverage Audit](references/states.md) and [Anti-Slop pass](references/anti-slop.md). This is the default. |
| `designed deep` | Inventory the whole requested product or explicitly bounded area. Run the standard audit with high-risk state combinations and an independent coverage review. |
| `designed states` | Run a focused [State Coverage Audit](references/states.md) of applicable states, transitions, and high-risk combinations. Cover UI and UX unless explicitly scoped to one. |
| `designed ux` | Trace entry, decisions, completion, failure, and recovery using User journeys. Exercise relevant interactive states. Use component and workflow rules only where they explain task behavior. |
| `designed ui` | Limit the review to rendered screens and components. Start with Screen review and the Anti-Slop checklist, then apply relevant component rules. |
| `designed anti-slop` | Use the Anti-Slop checklist and its mapped rules for a focused visual review. |
| `designed polish` | Use the visual review to propose local visual refinements or changes to a shared component or token. Preserve the existing structure. |
| `designed accessibility` | Start at UX-09. Follow its relevant screen, component, and interaction checks through the task. |
| `designed stress-test` | Start at UX-06 and SCREEN-02. Check applicable failure, recovery, and content or layout extremes. |
| `designed consistency` | Start at SCREEN-13. Compare equivalent roles and states across available screens, components, and workflows. Use [PROMO-01](references/commerce.md#promo-01--consistent-conditions-and-numeric-promises) for eligibility conditions and numeric promises such as quotas. |
| `designed verify` | Recheck existing findings using their original rules and conditions. Follow the read-only verification procedure below. |

For `quick`, `audit`, and `deep`, follow [Audit coverage and verification](references/audit.md). Inventory the scope and record the planned checks before testing. Run the audit validator on the evidence and use its outcome as the reported status. Keep each known gap visible.

Use [Components](references/rules.md) for interface patterns such as forms, navigation, and tables. Use [Interactive controls](references/controls.md) for behavior such as filtering, editing, and gestures. Use [Workflows](references/workflows.md) for onboarding, sharing, and messaging. Use [Commerce](references/commerce.md) for discovery, product selection, carts, checkout, payments, and billing. Apply relevant rules to both task behavior and visual presentation. Judge a missing feature only when the evidence shows that the task requires it.

Use [Design Systems](references/design-systems.md) to check shared tokens and themes, variant coverage and naming, adaptive component layout, and implementation-ready design assets when those are in scope. Apply it when these decisions affect the requested review.

Use [Media & Playback](references/media.md) for audio and video playback, previews, live transcripts, and image magnification. Follow GALLERY-01 for item selection and carousel rotation.

For motion within scope, start with [SCREEN-08](references/screen.md#screen-08--motion-and-continuity) and check reduced motion. Use HOVER-01, SWIPE-01, or DRAG-01 for gestures and hover, GALLERY-01 for carousels, FEEDBACK-01 for notifications, and UX-05 for confirmed success.

## Establish product context

Use the brief, supplied materials, and observed interface to identify the audience, user intent, task risk, and whether use is first-time, occasional, or repeated. Respect project constraints. Label inferences and keep unknowns explicit. Give priority to the tasks and consequences that matter for this product.

| Product | Prioritize when relevant |
|---|---|
| SaaS | First useful result, recurring workflow efficiency, roles, and reliable state across sessions. |
| Ecommerce | Start with [Commerce](references/commerce.md). Trace product comparison, total cost, checkout recovery, and order confirmation. |
| Finance | Amounts, units, and timing before commitment, plus clear transaction status and recovery. |
| Dashboard or report | Start with [Dashboard metrics](references/rules.md#dashboard-metrics). Check the opening answer, comparison basis, and reconciliation across filters and supporting records. |
| Mail | Fast triage and retrieval, saved drafts, clear recipients, and reliable send status. |
| Landing page | A clear proposition, relevant proof, and an obvious next action. |
| AI product | Clear capabilities, visible progress and uncertainty, review of outputs, and control over consequential actions. |

## Inspect and report

For relevant UI checks, web UX overflow checks, and verification, run available automated measurements when the inputs and task scope permit. Use [Measurements](references/measurements.md) to choose the tool and interpret the evidence. Follow the web measurement procedure for in-scope UX overflow even when visual review is out of scope. Measure the exact authorized app window on macOS or the foreground test app's viewport on an explicitly authorized iOS Simulator. Confirm geometry against the visible interface. Respect explicit no-code and read-only constraints.

For `designed quick`, `designed audit`, `designed deep`, and `designed states`, inventory applicable states within the selected depth and use available tools to explore them within the user's authorization. Report coverage separately from findings. In the three audit modes and `designed ux`, check representative populated views. Expand relevant controls and error lists when safe, then follow the task through those states at relevant sizes. In `designed ui`, inspect in-scope rendered states for visual issues. Other review modes keep their focused scope. Apply the State Coverage Audit within that scope when requested as a modifier.

1. Preserve files, designs, and interfaces during the audit. Inspect the supplied views or running interface at the requested sizes and states. Distinguish visible evidence, reproduced behavior, and hypotheses. Use authorized test data and environments for checks that require state changes. Stop before live payments, submissions, messages, or record changes unless separately authorized.
2. Use **UX findings** for issues reaching, completing, or recovering within a task. Use **UI findings** for separately observable visual problems. Whenever the review checks both UX and UI, include both headings even if one area has no findings. Whenever the review covers UI evidence, open **UI findings** with a brief statement of the intended direction, what to preserve, and the recommended visual change level with its reason.
3. Rank findings by severity within each section and number new audit findings continuously across sections. For each finding, give its location or state, rule ID, evidence, user impact, proposed fix, and verification check. Include a severity label and a brief rationale grounded in the evidence. Report one finding per underlying cause under the heading that best reflects its direct impact. When distinct findings share a fix, describe it once and reference the related numbers.
4. Use the smallest fix the evidence supports. For a repeated issue, show the repeated evidence and name the common flow, layout, component, or token. Preserve sound design, content, order, and brand choices. Use English for interface text and suggested copy unless the user requests another language.
5. Record the states, viewport sizes, and input methods exercised where they affect the result. State which requested checks found no issues and which states or behaviors remain unverified. Name material access and measurement limits. Classify evidence using [UX research and evidence](references/research.md). Distinguish direct observations and reproduced behavior from hypotheses and research needs. Keep the last two and optional treatments outside the numbered findings. Identify all findings a shared fix would address. When you propose changes, end with one direct question asking which numbered items to implement or whether to implement the full list. This applies to requests for review and recommendations. For example, “Which numbered items should I implement, or should I implement the full list?” Skip the question for verification, when the user requests only a report or no follow-up, when there are no proposals, or when implementation is already authorized. Obtain authorization before changing files, designs, or interfaces.

### Severity

Use the same scale for UX and UI. Consider the impact, how often users encounter the issue, whether it persists or recurs, and the available recovery. Describe frequency from the evidence and mark it unknown when you cannot establish it. Use judgment and avoid numeric scores.

| Severity | Anchor |
|---|---|
| Critical | The issue blocks an essential task with no viable recovery, or creates a credible risk of serious harm or irreversible loss. |
| High | The issue significantly disrupts a core task, causes a consequential mistake, or requires costly recovery or a burdensome workaround. |
| Medium | The issue causes meaningful confusion, delay, or rework, and users can recover or finish through a practical path. |
| Low | The issue has a small, observable effect such as a brief hesitation or minor loss of readability. |

Rate the user impact independently of the visual change required. A severe issue can have a local fix.

## Visual review

Use this sequence whenever visual review is in scope.

1. **Establish direction.** Identify what should draw attention first. Describe the intended character through choices such as density, contrast, and pacing. Ground the direction in the brief, product materials, or related screens. Label provisional conclusions.
2. **Identify what to preserve.** Use SCREEN-07 to look for a recognizable detail that helps users understand the product. If present, explain what it communicates and where it belongs.
3. **Review composition.** Use SCREEN-01 and SCREEN-02 to inspect the whole rendered view before zooming in on components. Follow the reading order through the main action and its result. Recheck grouping when content wraps or panels move.
4. **Compare equivalent elements.** After inspecting components, use SCREEN-13 to compare the same roles and values across regions, states, and screens. Distinguish purposeful variation from drift.
5. **Run the Anti-Slop pass.** For the three audit modes, `designed ui`, and `designed anti-slop`, assess each applicable checklist item against the rendered evidence. Note material limits. Use the canonical rule IDs in findings and count a shared cause once.
6. **Recommend the smallest justified level.** Base it on the cause and impact. A preference, isolated pixel difference, or unfamiliar style alone does not justify a change. When evidence is insufficient, state the missing check and withhold a verdict.

| Level | When to recommend it |
|---|---|
| No visual changes | The inspected views support the task and no concrete visual problem remains. Say what works and keep any independent UX findings. |
| Targeted polish | A local adjustment or a shared component or token can address the issue within the current layout. Name the affected instances. |
| Structural redesign | The arrangement repeatedly obstructs the task across relevant states or widths and smaller fixes would leave the obstruction in place. Explain why and limit the proposal to the affected structure. |

When a proposed After view is available, audit its render on its own at the intended delivery size. Check graphic anchors and shared label and action baselines with SCREEN-02. Check chart fidelity with DASH-08. Keep existing typefaces unless the brief calls for a change or legibility requires one (SCREEN-03). Use the applicable Anti-Slop checks to remove stacked separators, frames, and duplicated metadata where spacing and alignment already make the relationships clear. Keep treatments that support the task or product identity.

Compare the proposal with the original for missing navigation, actions, or recovery paths using SCREEN-05 and UX-06. Record any checks that require a working interface.

## Verify

Use the original finding numbers, rule IDs, and verification checks. Recheck the original conditions and record observed evidence. Keep verification read-only. Move to Approved changes if the user authorizes implementation.

For a state-related fix, rerun the affected [states and transitions](references/states.md#recheck-after-fixes), including any combination that exposed the issue.

| Status | Meaning |
|---|---|
| Fixed | The original verification check now passes. |
| Still present | The original issue remains under its reported conditions. |
| Regressed | An earlier passing check now fails or the issue has worsened. |
| Unverified | The original check, evidence, or access needed to determine the result is missing. State what is missing. |

Report each existing issue once under its original number. If a check reveals a distinct new issue, assign the next available number without renumbering prior findings.

## Approved changes

1. Implement only the approved items and keep their original numbers. Reuse existing components, design tokens, and interaction patterns. Request any missing files, access, or authorization needed for a specific item.
2. Run Platform Detection before verification. Re-run affected tasks from their normal entry through the outcome and relevant recovery paths. Recheck affected states, transitions, and risk combinations using the same procedure as in Verify. Compare visual changes before and after at the same sizes and states. Recheck composition, affected peers, defining product cues, and original breakpoints.
3. After any agent edit to the interface, rerun the applicable [Anti-Slop checks](references/anti-slop.md) on the updated render before reporting completion. Include newly introduced elements, affected peers, and relevant states. Fix regressions within the approved scope and recheck the result. If a render or state is unavailable, report the missing check as **Unverified**.
4. Test changed interactions with keyboard and touch where supported. Check reduced motion when animation changes. Report implementation and verification by finding number using the statuses above.
5. When changes follow a structured audit, add each implemented finding and its fresh verification evidence to the coverage report. Rerun the audit validator and report the updated status. Keep the original audit results and finding numbers as the baseline.

## Rule maintenance

When the user explicitly asks to update the rules, compare each candidate across the rulebooks. Consider the task, trigger, user effect, and fix. Skip concepts the rules already cover. Extend the best existing rule and keep its ID. Preserve alternatives, their conditions, and explicit user exceptions. Assign a new ID only when the candidate calls for a distinct design decision.

When a tutorial supplies evidence, identify what the demonstrated interface does. Keep editor controls, captions, music, and filming layout distinct from the interface and its behavior. Treat a staged comparison as an illustration until its user effect is verified. Preserve the purpose of a technique and check whether it obscures actions, makes errors harder to recognize, or delays critical feedback.

Write self-contained English. Use **When**, **Avoid**, **Do**, and **Verify** for rules. Omit attributions, external source links, and source timestamps from rulebooks and audit findings. Keep relevant evidence, reproduction details, and local references.
