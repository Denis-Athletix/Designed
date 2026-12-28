# Audit coverage and verification

Use this process for `designed quick`, `designed audit`, and `designed deep`. Keep the scope and inventory available while running checks. Report coverage apart from findings. A complete audit can uncover issues.

## 1. Choose the depth and inventory the scope

Follow the [required preflight](passes.md#preflight). Record the platform and inspected layers. Identify the user tasks, applicable roles and environments, and boundaries of the requested audit.

| Mode | Inventory and test depth |
|---|---|
| `quick` | One screen, its primary task and relevant reachable states. Include a visual pass, a task check, Anti-Slop, and a sample of applicable states. Report UI and UX findings under their own headings. |
| `audit` | Every screen and material task in the agreed scope. Inventory applicable components, states and transitions. Include accessibility, motion, stress, consistency and measurements where applicable. |
| `deep` | All standard audit checks for the requested product or explicitly bounded area. Use all relevant discovery sources, account for the full rule library, test high-risk variants and combinations, and have a separate reviewer reconcile the coverage. |

Build the inventory from available evidence. Compare navigation and observed flows with route definitions, screen registries, story catalogs, feature flags, product maps, and authorized role or platform variants when available. Look for alternate entry routes, overlays and dialogs, and non-navigation screens such as error recovery. Give each distinct screen or significant overlay a stable ID and a source locator. Record alternate entry points and variants under the same screen when they share the same checks. List excluded areas with the scope decision that excludes them. Record an applicable screen whose source exists but whose runtime is unavailable as an inventory entry with unverified checks.

Cross-check the inventory before testing. When a later pass reveals an in-scope omission, add the missing item and checks. Keep discovered checks and their status in the agreed scope. When missing access to an in-scope source limits discovery, add an `inventory` check under a related known screen. Mark it `unverified` and name the unavailable source and what it could reveal. Keep this gap visible even when all known screens have evidence.

## 2. Plan the checks

Map each inventory entry to the [review passes](passes.md) and [state coverage procedure](states.md). Plan checks for the relevant component, journey step, state or transition, viewport or window size, and input method. Include meaningful failures and recovery paths. For material task transitions, plan which values must change together and which stale details must disappear. For narrow compositions, trace the decision detail, action and completion or recovery in the applicable states. Keep hard-to-reach conditions in scope. Include test data, role, platform layer, and other conditions where they affect the result. Use separate rows when checks need distinct evidence or can have different verdicts. Sample equivalent instances only when they share the relevant behavior and render.

Assign each row a stable ID and a group. Use these group keys.

| Group keys | Use |
|---|---|
| `platform`, `inventory` | Confirm the runtime and the screen's inventory source. |
| `ui`, `ux`, `states` | Inspect the rendered screen, follow the user journey, and exercise applicable states. |
| `anti-slop` | Record the individual checklist ID with its rendered observation or applicability reason. |
| `accessibility`, `motion`, `stress`, `consistency`, `measurements` | Record specialized checks and tooling gaps. |

Plan a row for each base group on each screen. The base groups are `platform`, `inventory`, `ui`, `ux`, `states`, and `anti-slop`. For `audit` and `deep`, include the five specialized groups on each screen and a row for each [Anti-Slop checklist item](anti-slop.md). Keep a separate row for a checklist item even if it shares evidence with other items. Record why an inapplicable specialized group or checklist item cannot affect the screen.

Plan UX checks for [capabilities or elements the task may require](passes.md#missing-capabilities-and-elements) when they are absent from the observed inventory. Include the needed role, state and alternative routes. Use an unverified result if the evidence cannot establish the need or show whether an alternative works.

Select relevant rule IDs using the [routing catalog](passes.md#preflight). Platform, inventory and measurement rows may use an empty rule list. Each Anti-Slop row needs one checklist ID and may also list its canonical rule. The other groups need at least one canonical rule per row. Use the corresponding canonical rule for an Anti-Slop finding. For `deep`, account for every canonical rule in a planned check or a reasoned exclusion. When ruling out a family, inspect headings and applicability conditions. Read the full rule body for applicable checks. Group exclusions only when the same reason applies throughout the requested scope. Keep applicable rules with inaccessible conditions in the checks.

## 3. Execute and record evidence

Run the [UI](passes.md#ui), [UX](passes.md#ux), and [Anti-Slop](passes.md#anti-slop) passes separately under planned conditions with authorized environments, accounts and data. Use [Measurements](measurements.md) where supported and confirm signals in context. Capture enough evidence to repeat each check. Use an artifact locator, route, screen label, fixture name or action trace and a specific observation. Record the condition and result. A journey transition needs an observed trigger and outcome. An image establishes what it depicts. Use redacted evidence and paths appropriate to the current audience. Apply [UX research and evidence](research.md) to distinguish direct observations and reproduced behavior from hypotheses and research needs.

| Verdict | JSON status | Required evidence or reason |
|---|---|---|
| Passed | `checked` | Evidence of the observed result that satisfies the check. |
| Failed | `issue` | Evidence of the observed problem and its numbered finding. |
| Unverified | `unverified` | The reason the check could not be verified, such as missing runtime, data, access or tools. |
| Not applicable | `na` | A specific reason the case cannot apply within scope. |

Each base group needs observed coverage on each screen. Use the focused `designed ui` mode when the user asks for a visual-only review. A screenshot-only audit may have unverified journey checks.

## 4. Reconcile the plan and report

Save a plan before exercising the interface. Keep the audit artifacts outside the target project when the project is read-only. If the user requests no file writes, pass the plan and report together on standard input.

Use a JSON plan with `mode`, `scope`, and `platform` strings. The `inventory` array contains objects with a unique `id` and `source`. The `checks` array contains objects with `id`, `screen`, `group`, `subject`, `state`, `size`, `input`, and a `rules` array of IDs. The `screen` field references an inventory ID. Provide a nonempty string for each string field. Where a dimension has no physical value, describe the context, for example `"size": "source inspection"`. Deep plans may include `exclusions` objects with `rules` and `reason`.

Use a JSON report with an `author` and a `results` array. Reference the planned check by `id` and use its result as the `status`. Supply `evidence`, `reason`, and `finding` when required by the result. Use finding numbers as stable strings across check rows, the written audit, and later verification. Leave a planned check in place when evidence is unavailable. In new reports, classify evidence on result rows and fix rechecks with `evidenceKind` when you supply evidence or record research uncertainty. Use `observed`, `reproduced`, `hypothesis`, or `research-needed`. Mark planned checks supported only by `hypothesis` or `research-needed` as `unverified` and give the reason or needed research. Use `observed` or `reproduced` for `checked` and `issue` results and fix rechecks. The validator accepts older reports without `evidenceKind`.

### Independent review

For a [routine screenshot review](screenshot-review.md), use the guided and independent product designer passes followed by local reconciliation. Keep coverage gaps in the report. Apply the wider coverage review below when the audit calls for it.

Follow the [independent review](passes.md#independent-review) and [reconciliation](passes.md#reconcile) procedures. In the comparison phase, check inventory, applicability and exclusions, and the evidence for required and high-risk cases. Keep unresolved omissions and disputed checks in the report. In `deep`, add and test confirmed omissions before requesting a re-review. If no independent reviewer can participate, record the self-review and keep `deep` coverage partial.

Record the `review` object with the independent `reviewer` identifier, the `evidence` of what they reviewed, and a `missing` array of unresolved items. The reviewer must be distinct from the report author.

Run the separate [product designer review](passes.md#product-designer-review) and report its evidence or fallback in the written audit. Include confirmed omissions and unresolved in-scope checks in the plan and coverage report.

### Verification after edits

When implementation was authorized, list each implemented finding in `fixes` as an object with its `finding` and fresh `evidence`. Run the original check under comparable conditions and include its outcome. Record a fix whose verification could not run without marking it verified. Retain the original observations for comparison. Recheck relevant adjacent states and regressions before claiming a fix passed.

## 5. Validate and present the coverage summary

Run the installed [audit validator](../scripts/validate-audit.py) with Python 3.10 or later. Pass the plan and report filenames, or pass `-` in place of the report filename to read it from standard input. To use only standard input, pass a single `-` argument and supply an object containing `plan` and `report`.

```sh
python3 /path/to/designed/scripts/validate-audit.py plan.json report.json
```

Use the JSON output fields `status`, `coverage`, and `problems`. `COMPLETE` exits 0 and means the required checks have coverage against the declared plan. `PARTIAL` exits 1 and names coverage gaps. `INVALID` exits 2 and means the validator could not evaluate the report. Fix data errors and rerun. If validation cannot run, report the gap and keep the audit partial.

Give the user the mode, scope, platform and validator status. Summarize checked versus applicable screens, components, UI states, UX journeys, Anti-Slop items, tested sizes, and fix rechecks where in scope. Compute counts from distinct planned items at the stated level and identify any deliberate sampling. Use the validator counts for the dimensions it reports. Keep the [state coverage tables](states.md#report-coverage), proposed findings and outstanding validation gaps visible. A finding counts as covered when the evidence confirms it. An excluded case does not contribute to the applicable denominator.

Before delivery, run the [lost-finding validator](passes.md#validate-the-reconciled-report) on the written report as well. Keep the displayed finding number used by the coverage report and the stable candidate ID together in each retained heading.

Surface the [significant UX risks](passes.md#significant-ux-risks) after platform coverage in the written audit and user-facing summary. State each risk's unresolved condition and verification check. Keep confirmed defects in their numbered findings.

The validator checks the supplied inventory, rule coverage, report structure and evidence fields. Claims about which screens exist and what happened at runtime depend on the discovery sources and the underlying evidence. Use independent review to check the plan against those sources and spot gaps that the validator cannot see.
