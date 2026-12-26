# Two-pass screenshot review

Use this procedure when the requested outcome is a routine review of supplied static views. It covers visible design, task cues, and consequential risks the evidence supports. Record the captured states and platform, then mark runtime and missing state coverage as unverified. For deep reviews, separate coverage requirements, or an authorized working surface that can resolve material uncertainty, follow the applicable procedures in [Review passes](passes.md) and [Audit coverage](audit.md).

## Guided review

Use one review call with the original captures, task, scope, known product constraints, and matching rules from [Preflight](passes.md#preflight). Keep the UI, UX, and Anti-Slop checks distinct within this call. Use the following order.

Before judging the design, note the intended audience, task, use conditions, success criterion and relevant product or brand constraints from the brief and available evidence. Identify which of those facts are inferred or unknown. Choose a plausible use case that changes the checks, such as first use, repeated work, keyboard-only access or an interrupted mobile task. Walk that case to the next decision or outcome the evidence supports. Treat this as a review scenario and keep behavior beyond the capture unverified.

1. Inspect UI at delivery size. Identify the intended focal information or action and its strongest visual competitor. Check the whole view for competition from controls, prominent panels, graphics, status accents and navigation. Explain which elements compete, which cue creates the conflict, and what scanning, reading or choice it impairs. Put hierarchy problems that impair the primary task ahead of local polish. Specify the rendered cue the fix changes and compare the two elements after the change.
2. Trace UX from the entry evidence through the user's next decision, action and expected outcome. At commitment, list the material facts the user needs. Compare them with the facts visible near the action. Report the exact missing fact and which decision it changes. Keep additional steps, alternate routes and runtime behavior unverified when the evidence ends at the capture.
3. Apply the matching Anti-Slop checks to the rendered evidence. Use the pattern's task effect and exceptions to decide whether to raise a defect. Recognize when accent color, borders, badges, motion cues or other presentation supports the task.
4. Check the normal visible path for actionable absence. For a pending task, distinguish progress or current stage from elapsed or remaining time. For a known reversible change, check whether the result exposes undo. For a scope change, check whether users can remove one applied filter while keeping others. Where relevant, check whether a known link looks actionable, each status indicator has a clear owner, and users can interpret chart marks from direct labels or a legend. Limit each conclusion to the evidenced state. Separate uncertainty about functionality or alternatives.
5. Record significant UX risks when the task and a specific cue support a consequence such as a meaningful error, blocked decision, lost work, or recurring friction. Give each risk a condition and a practical check. Document incidental runtime questions as check notes. Rank by task consequence and supported exposure. When comparing items with similar consequence and exposure, put actionable visible issues first.

### Checks for the captured task

Use each check only when the state and task make it relevant. Compare elements at the supplied size and describe the exact evidence. Keep confirmed visible defects separate from runtime checks for behavior, reachability, accessible names and alternate paths.

| Condition | Guided check |
|---|---|
| A task demands comparison, memory or a series of choices | Identify which facts users must compare at once or remember across steps. Check whether labels, grouping and nearby context support the decision. Check whether disclosure hides necessary facts. Use observed friction or a specific conditional consequence to judge the load (UX-02, UX-03, UX-14). |
| An empty or populated field, or an apparently unavailable primary action | Check whether a visible label identifies the field independently of a prompt inside it. Check its persistence in the captured states and test any unseen entry state separately. For an unavailable action, look for a visible unmet requirement and how to satisfy it. Verify whether it actually blocks the action on a working surface (FORM-02, BUTTON-01). |
| Navigation or a group of shortcuts | Check for a persistent current-location cue and recognizable destination labels when icons are unfamiliar or ambiguous. Compare the visual emphasis of shortcuts with each other and with the primary task. Equal emphasis is appropriate for peer actions with equal priority. Flag it when it obscures a priority the brief or task establishes (NAV-02, NAV-03, SCREEN-01, BUTTON-02). |
| A picker or selected-items summary | Check for a year jump or direct entry when the task requires dates far from the initial view. Look for suitable lookup when the known option set is large or hard to scan. When a decision depends on which values are selected, check whether users can see or reveal their identities. A count can summarize the set when users can inspect its members where needed. Verify shortcuts and alternate paths before concluding they are unavailable (DATE-01, CHOICE-02, PICKER-01, BULK-01). |
| A colored surface, backdrop, chip or prominent secondary cue | Compare its relative emphasis with the task's focal information or action. Identify the relationship that makes the focal item harder to find. Preserve color that makes a useful status, selection or category easier to recognize (SCREEN-01, SCREEN-04, BADGE-01). |
| A destructive action beside a routine action | Check spacing, names, icons and emphasis to see whether the actions and their outcomes are distinct. Check whether the pictured state gives enough context to avoid choosing the wrong action. Verify the actual outcome, safeguards and recovery separately (SCREEN-05, TABLE-01, CONFIRM-01, UNDO-01). |

In visual direction, identify a specific rendered choice that works and the role it serves. Tie proposed changes to the most consequential issue and compare the same cues in the same state. Keep heuristic scoring optional. When requested, apply the [evidence anchors](passes.md#heuristic-scores-on-request) to the inspected states and report scores separately from finding severity and coverage.

## Independent product designer review

Use a second call in a fresh context. Supply the same original captures, task, scope and known constraints, and the output format below. Ask the reviewer to work as a product designer and walk the experience toward the user's goal. Ask for evidence, user impact, the smallest supported fix, and verification. Include successful choices in the visual direction. Withhold the guided checklist, loaded rules, intermediate outputs, rankings and all proposed fixes. Record the independent output before comparing the results. Follow the [self-review procedure](passes.md#product-designer-review) if a fresh reviewer is unavailable.

## Review output

Each call returns a JSON object with `coverage` and `visual_direction` as short text and a `findings` array. An empty array is valid. Order candidates by task consequence and exposure. Keep each cause short and specific to the affected element or relationship. Describe cause identity separately from its evidence, impact and fix.

| Field | Content |
|---|---|
| `title` | Short title that names the observation. |
| `evidence_basis` | `observed_ui` for a visible defect, `observed_ux` for an evidenced task effect, or `potential_ux` for a conditional impact. |
| `priority` | `critical`, `high`, `medium` or `low` using the [severity scale](../SKILL.md#severity). Use `note` for a `potential_ux` check with incidental or unsupported task impact. |
| `task_impact` | `primary` when the defect materially impairs the main scan, decision or action. `secondary` for other task friction. `polish` for small local effects. Optional for existing inputs. |
| `condition` | Location and captured state or tested step. |
| `rule` | Matching rule ID if known. An independent reviewer can omit this field. |
| `cause` | Specific root cause or suspected cause. |
| `evidence` | Concrete, locatable observation in the supplied material. |
| `impact` | Supported effect or conditional task consequence. For a check note, explain why the risk has limited applicability or support. |
| `recommendation` | Smallest proposed adjustment, conditional if warranted. For visual competition, name the affected element and the rendered cue to change, such as emphasis, size, separation or position. |
| `addresses_cause` | Explain what changes in the original failure. For visual competition, describe the resulting relative prominence. |
| `fix_changes` | List the proposed change types. Use `visual_hierarchy` when the proposal changes the cause of competition in the rendered view. Other types are `copy`, `behavior`, `content`, `layout` and `other`. Copy alone leaves competing visual treatments in place. Optional for other causes. |
| `verification` | Starting state, action if applicable, and expected outcome. For visual competition, compare the same elements at the captured size and state. |
| `conditional_context` | Missing fact and condition under which to act. Required for `potential_ux`. |
| `merge_key` | Optional `location/element/defect` identity for an unambiguous cause. Use short lowercase hyphenated fragments. Identify the captured state or region, affected element, and the actual failure. Leave blank if uncertain. |
| `identity` | Structured identity using lowercase hyphenated slugs for `surface`, `state`, each role in `elements`, and `failure`. Use stable task and element names anchored to the capture. Record both roles when a relationship fails. Use `visual-competition` when treatments compete for attention. Leave the identity blank when a shared cause is uncertain. |

## Local reconciliation

Run the bundled script with both untouched outputs and a new or empty local output directory. It runs the reconciliation validator locally and requires no review call.

```sh
python3 "/absolute/path/to/designed/scripts/reconcile-screenshots.py" guided.json independent.json output
```

The script assigns stable candidate IDs. It matches structured identities within one evidence basis. It accepts known failure synonyms and corroborated label variations. Distinct states or conflicting element roles stay separate. For older inputs, it uses a shared `merge_key` or the recorded condition and cause after normalizing case and whitespace. It retains unmatched candidates for review, including findings from a single reviewer. The source inventory preserves each original observation and proposal.

When both calls reviewed the same single capture, add `--same-capture` to the command. This enables conservative matching across the two reviews when both the visible evidence and the corrective action point to the same target. Keep this flag off for multiple captures. Conflicting quantities, corrective directions or targets leave the candidates separate. Use the same flag when rerunning the validator on these outputs.

The script prioritizes critical issues and material task effects ahead of local polish. Within those levels it orders by severity, then gives the primary task precedence. Explicit check notes remain outside the findings. For visual competition, the selected fix must address the rendered hierarchy. The script can use a merged candidate's proposal if it addresses that cause. When none does, it retains the defect and marks the fix for revision. The output includes the source inventory, disposition records, validated Markdown draft and compact ordered JSON projection.

Compare the draft with the evidence before delivery. Confirm the strongest task-relevant cues and gaps survived. Apply [Reconcile](passes.md#reconcile) to unresolved duplicates, disagreements, rule matches, missing context and unjustified severity. A reviewer must verify the evidence and causal fit. Local checks validate structure and preservation, including candidates from just one review. Re-run the validator after changing the draft or dispositions. If a material decision requires access beyond the captures, use the applicable coverage and verification procedures or report the gap.
