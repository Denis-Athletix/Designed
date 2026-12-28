# Design stages

Use Designer, Revision and Final visual review for every [Create and Improve](create-improve.md) deliverable. Use separate persona and critic passes only when their conditions below apply.

## Designer

Use the brief, existing product, audience, task and platform. For Improve, inspect the normal entry and capture the affected conditions first. Use [Derive design direction](create-improve.md#derive-design-direction) to connect the product's character and visual cues to the user's decisions.

### Composition

Start with one strong composition grounded in the brief or observed task. A short text wireframe is enough. Show the lead, reading order, action groups and decision context at relevant narrow and wide sizes. Use [SCREEN-01](screen.md#screen-01--hierarchy-and-composition) to set the lead and action emphasis in each task-defining state. Use [SCREEN-02](screen.md#screen-02--spacing-alignment-and-responsive-layout) to preserve decision details during reflow. Apply [CHOICE-02](rules.md#choice-02--visible-choices-and-dropdowns) where the task needs a choice control.

Sketch a second structural option when the user requests alternatives or a specific uncertainty could change task success. For example, frequent row actions may warrant direct access when a secondary menu would slow repeated work, while visible controls on every row may displace record details at narrow widths. Name the uncertainty and compare the options on the affected task, width or state. Record the chosen composition and the evidence or assumption behind that choice.

### First render

Build the chosen direction within scope. Use the selected recipes and the [build and render checks](create-improve.md#build-render-exercise-correct-and-recheck) to capture the first render and important states. Run available [automated measurements](measurements.md) for the actual states, sizes and platform. Establish a working first task path using the build and render checks before forming a visual verdict. A static artifact supplies rendered evidence and leaves runtime unverified. Save matched captures and measurements for revision.

Run a separate [persona journey](persona-journeys.md) for a complex task where success depends on unaided discovery, a decision across steps, recovery after a consequential failure, or return to saved work. Use direct state and interaction checks for a straightforward page or localized change. Honor explicit persona requests. Record the reason for running or skipping the separate journey.

### Decide whether to involve a critic

Invoke an independent critic before revision only when an observed material visual risk needs fresh judgment. Successful task execution can coexist with material visual risks. Invoke the critic when the render shows competing or missing hierarchy cues, repetitive controls or frames that impede scanning, decision context lost on mobile, or ambiguous emphasis in an important state. Tie the decision to an actual render or task observation that reveals a visual cause. Use persona observations to locate the affected state and capture the visual risk. An unclear choice between material revisions can warrant critique when the render shows the tradeoff.

Record **Invoked** with the relevant state, viewport or input, observed issue, and task consequence or question for the critic. Record **Skipped** when the inspected evidence needs no independent judgment before revision. Cite what the render and any applicable persona journey showed, plus any unverified conditions. In either case, run the [final visual review](#final-visual-review).

## Critic

When the [critic decision](#decide-whether-to-involve-a-critic) calls for a review, use a fresh reviewer in a separate context where authorized and available. Give them the user task, relevant constraints and actual renders with neutral labels for size and state. Keep the intended hierarchy, design rationale, variant provenance, prior verdicts and persona observations out of the first read.

1. Record the [SCREEN-01 first-glance read](screen.md#screen-01--hierarchy-and-composition) for each render before comparison or discussion. Inspect at viewing size to confirm the cue and the task consequence. Record which parts work and where a competing or missing cue changes the apparent priority.
2. When comparing available versions, match the viewport, theme, task state, and representative data. Use neutral variant labels and vary presentation order across cases. Record which version better supports the task and why. Allow a tie or insufficient evidence. Give the specific state, cue, consequence, and recheck for each material finding.
3. Share the independent observations before revealing version identities and reconciling them with design intent and applicable persona or runtime evidence. Use SCREEN-02 and applicable [Anti-Slop checks](anti-slop.md) when they explain an observed problem. Mark behavior that still needs runtime verification. Record expert visual observations as such.

When a fresh reviewer is unavailable, run the same rendered review yourself. Record the independent review as **Unavailable** and label the fallback a self-review.

## Revision

Review the first-render evidence and any critic findings in a revision pass, even when the critic was skipped. Make supported, scoped changes or record why the composition is ready as rendered. Preserve an effective treatment when the only difference is a relative style preference. Keep the user's requested constraints and working task paths. Record why a material suggestion was deferred or left unverified. For hierarchy changes, capture matching renders and record which cue now leads, what changed its relative prominence, and whether users can still find secondary actions and recognize the state.

Follow the [build, render and verification loop](create-improve.md#build-render-exercise-correct-and-recheck). Recheck the same states and sizes after changes. Rerun an applicable persona journey when revision affects the observed path. Exercise affected behavior, run available automated measurements at each affected condition, and run available tests. Run the [final visual review](#final-visual-review) before handoff.

Deliver the final artifact and verification evidence. Include the chosen direction, any material composition tradeoff, the critic decision and its basis, and the limits of the checks.

## Final visual review

1. Review the final rendered artifact independently even when all task checks pass, revision needed no edits, or the earlier critic was skipped. Give a fresh reviewer the task, constraints and rendered evidence. Follow the [critic procedure](#critic) for the first read and disclosure order. If a fresh reviewer is unavailable, run a labeled self-review and mark the required independent review **Unverified**.
2. Inspect every in-scope screen and important state at the relevant widths, themes and content. Note the lead, readability, product cues and layout at viewing size. Apply the [final Anti-Slop checks](anti-slop.md#final-review-for-create-and-improve) and inspect the actual render behind each automated candidate.
3. Pair the first and final captures by screen, viewport, theme, visible state and data. For Improve, compare the pre-change captures as well. Record what improved, what regressed, and which conditions lack a reliable match. For a regression, name the cue that worsened, its effect on the task and the matching captures. Mark unavailable comparisons **Unverified**.
4. For a verified regression from an isolated visual change, [run a scoped visual rollback](visual-rollback.md) automatically within the existing Create or Improve authorization. Correct other confirmed in-scope regressions with a selective revision and matched verification. Check that the correction preserves the working task and verified improvements. When promotion is blocked, preserve the current files and report the failing or missing condition.
5. Recheck the delivered revision at the same conditions. Repeat the affected visual, Anti-Slop, behavioral and available automated checks. In the handoff, include the review result, material comparisons, corrections and unresolved evidence gaps.
