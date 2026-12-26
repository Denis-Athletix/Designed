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

Read the JSON status. On `updated`, re-read the installed `SKILL.md` and use the refreshed references and scripts. Then run the preflight without repeating the update. On `current`, proceed to the preflight. On `skipped` or `offline`, or when the host cannot run the command, briefly report the reason and use the local skill. Honor network and filesystem permissions.

## Required preflight

1. Identify the target, user task, review mode, and evidence limits. Run [Platform Detection](references/platforms.md#platform-detection).
2. Identify the components, workflows and states in scope from the available evidence.
3. Follow the [routing catalog](references/passes.md#preflight) and read only the matching rule blocks. Select the checks before evaluating the interface. For verification, start with the original rules and conditions.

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

## Run the review

Run [UI](references/passes.md#ui), [UX](references/passes.md#ux), and [Anti-Slop](references/passes.md#anti-slop) as distinct passes in the three audit modes. In focused modes, run only the passes and checks in scope. Record **Passed**, **Failed**, or **Unverified** for every applicable check. Ground each verdict in evidence for the specific condition and state what evidence is missing when needed.

For every reviewed component in a new report, follow [Component evidence](references/passes.md#component-evidence). Record **Visible defect**, **Potential risk**, and **Runtime verification** separately.

For a routine screenshot-only review, use [Two-pass screenshot review](references/screenshot-review.md). Keep the UI, UX and Anti-Slop checks distinct inside the guided pass. Use a fresh product designer for the second pass when authorized and available.

For other new findings, follow [Independent review](references/passes.md#independent-review) and [Product designer review](references/passes.md#product-designer-review) within scope. Give each reviewer original evidence and record their candidates before showing earlier results. If a separate reviewer is unavailable, label any fallback as a self-review and state which independent review remains unverified. Follow [Reconcile](references/passes.md#reconcile) and run the [lost-finding validator](references/passes.md#validate-the-reconciled-report) on the report draft. For `designed verify`, retain the original finding numbers and report the verification statuses below.

## Establish product context

Use the brief, supplied product and design materials, and observed interface to identify who uses the surface, what they need to accomplish and how they know they succeeded. Record the setting, frequency, task risk and constraints that could change the assessment. Include the intended visual character and known access needs when relevant. Use the specific surface to judge whether visitors need to understand an offer, complete a workflow or do both. Label what you infer and name unknowns that could change a finding or proposed fix. Use the context to choose [task scenarios](references/passes.md#task-scenarios) and prioritize consequences.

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

Check for relevant capabilities and elements that the [task may require but the supplied view does not show](references/passes.md#missing-capabilities-and-elements). Check the normal path, applicable states and existing alternatives before making a claim about absence.

When the user requests heuristic scores, apply the [evidence anchors](references/passes.md#heuristic-scores-on-request) within the reviewed scope. Keep scores separate from finding severity and verification coverage.

1. Preserve files, designs, and interfaces during the audit. Inspect the supplied views or running interface at the requested sizes and states. Distinguish visible evidence, reproduced behavior, and hypotheses. Use authorized test data and environments for checks that require state changes. Stop before live payments, submissions, messages, or record changes unless separately authorized.
2. Surface every retained [significant UX risk](references/passes.md#significant-ux-risks) in its own section directly after **Platform coverage**, before the confirmed findings. Include the risks and decision conditions in a short user-facing summary even when the complete report is linked. Use **UX findings** for issues reaching, completing, or recovering within a task. Use **UI findings** for separately observable visual problems. Whenever the review checks both UX and UI, include both findings headings even if one area has no findings. If the review covers UI evidence, open **UI findings** with the intended direction, what to preserve, and the recommended visual change level with its reason.
3. Rank findings by severity within each section and number new audit findings continuously across sections. For each finding, give its location or state, rule ID, evidence, user impact, proposed fix, and verification check. Include a severity label and a brief rationale grounded in the evidence. Report one finding per underlying cause under the heading that best reflects its direct impact. When distinct findings share a fix, describe it once and reference the related numbers.
4. Use the smallest fix the evidence supports. For a repeated issue, show the repeated evidence and name the common flow, layout, component, or token. Preserve sound design, content, order, and brand choices. Use English for interface text and suggested copy unless the user requests another language.
5. Record relevant states, sizes and input methods. State which requested checks found no issues and which remain unverified. Classify evidence using [UX research and evidence](references/research.md). Keep hypotheses, research needs and optional treatments outside the numbered findings. Identify all findings a shared fix would address. When you propose changes, ask which numbered items to implement or whether to implement the full list. If you only propose investigating conditional risks, ask which checks to run. Skip the question for verification, report-only requests, absent proposals, and already authorized work. Obtain authorization before changing files, designs or interfaces.

### Severity

Use the same scale for UX and UI. Consider the impact, how often users encounter the issue, whether it persists or recurs, and the available recovery. Describe frequency from the evidence and mark it unknown when you cannot establish it. Use judgment and avoid numeric scores.

| Severity | Anchor |
|---|---|
| Critical | The issue blocks an essential task with no viable recovery, or creates a credible risk of serious harm or irreversible loss. |
| High | The issue significantly disrupts a core task, causes a consequential mistake, or requires costly recovery or a burdensome workaround. |
| Medium | The issue causes meaningful confusion, delay, or rework, and users can recover or finish through a practical path. |
| Low | The issue has a small, observable effect such as a brief hesitation or minor loss of readability. |

Rate the user impact independently of the visual change required. A severe issue can have a local fix.

## Visual change level

Recommend the smallest level the cause and impact justify. Require an observed effect on the task or product before proposing a visual change. When evidence is insufficient, state the missing check and withhold a verdict.

| Level | When to recommend it |
|---|---|
| No visual changes | The inspected views support the task and no concrete visual problem remains. Say what works and keep any independent UX findings. |
| Targeted polish | A local adjustment or a shared component or token can address the issue within the current layout. Name the affected instances. |
| Structural redesign | The arrangement repeatedly obstructs the task across relevant states or widths and smaller fixes would leave the obstruction in place. Explain why and limit the proposal to the affected structure. |

## Verify

Use the original finding numbers, rule IDs, and verification checks. Reproduce the original conditions and compare the same aspect of the interface before and after. Check that the underlying defect is resolved. For example, when two actions had equal visual emphasis, check their rendered treatments and relative prominence after any wording change. Keep verification read-only. Move to Approved changes if the user authorizes implementation.

For a state-related fix, rerun the affected [states and transitions](references/states.md#recheck-after-fixes), including any combination that exposed the issue.

Carry forward each applicable merge condition the user set. Verify the exact stated checks, report their outcomes and proceed with an authorized conditional merge only when every condition passes.

| Status | Meaning |
|---|---|
| Fixed | Direct evidence shows the underlying defect is resolved under its original conditions. |
| Still present | The original issue remains under its reported conditions. |
| Regressed | An earlier passing check now fails or the issue has worsened. |
| Unverified | The original check, evidence, or access needed to determine the result is missing. State what is missing. |

Report each existing issue once under its original number. If a check reveals a distinct new issue, assign the next available number without renumbering prior findings.

## Approved changes

1. Implement only the approved items and keep their original numbers. Reuse existing components, design tokens, and interaction patterns. Request any missing files, access, or authorization needed for a specific item.
2. Run the [preflight](#required-preflight) before verification. Re-run affected tasks from their normal entry through the outcome and relevant recovery paths. Recheck affected states, transitions, and risk combinations using the same procedure as in Verify. Compare visual changes before and after at the same sizes and states. Recheck composition, affected peers, defining product cues, and original breakpoints.
3. After any agent edit to the interface, rerun the applicable [Anti-Slop checks](references/anti-slop.md) on the updated render before reporting completion. Include newly introduced elements, affected peers, and relevant states. Fix regressions within the approved scope and recheck the result. If a render or state is unavailable, report the missing check as **Unverified**.
4. Test changed interactions with keyboard and touch where supported. Check reduced motion when animation changes. Report implementation and verification by finding number using the statuses above.
5. When changes follow a structured audit, add each implemented finding and its fresh verification evidence to the coverage report. Rerun the audit validator and report the updated status. Keep the original audit results and finding numbers as the baseline.

## Rule maintenance

When the user explicitly asks to update the rules, compare each candidate across the rulebooks. Consider the task, trigger, user effect, and fix. Skip concepts the rules already cover. Extend the best existing rule and keep its ID. Preserve alternatives, their conditions, and explicit user exceptions. Assign a new ID only when the candidate calls for a distinct design decision.

When a tutorial supplies evidence, identify what the demonstrated interface does. Keep editor controls, captions, music, and filming layout distinct from the interface and its behavior. Treat a staged comparison as an illustration until its user effect is verified. Preserve the purpose of a technique and check whether it obscures actions, makes errors harder to recognize, or delays critical feedback.

Write self-contained English. Use **When**, **Avoid**, **Do**, and **Verify** for rules. Omit attributions, external source links, and source timestamps from rulebooks and audit findings. Keep relevant evidence, reproduction details, and local references.
