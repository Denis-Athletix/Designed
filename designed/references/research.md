# UX research and evidence

Use this guide when recording UX evidence or deciding what a review should test next. Record the strongest evidence the audit actually has for each claim. Describe the view, task, input, and conditions where they affect the result.

## Evidence and report status

| Evidence | Meaning | How to report it |
|---|---|---|
| **Observed** | A direct observation from the available interface, screenshot, recording, measurement, or authorized research data. | Say exactly what is visible or recorded. Scope the claim to the source and conditions. |
| **Reproduced** | A result reached by carrying out specified steps in the test environment. | Include the starting condition, actions, outcome, and applicable platform, size, or version. State how many attempts produced the result when relevant. |
| **Hypothesis** | A plausible explanation or user effect inferred from incomplete evidence. | State what you expect to see, the people or tasks concerned, and what evidence could support or challenge it. Keep it outside numbered findings. |
| **Research needed** | A decision depends on evidence the audit cannot obtain. | Name the missing evidence, an appropriate method, and which decision it would inform. Mark any corresponding audit check unverified. |

A visible overlap can be observed in a screenshot. A form that loses data after Back is reproduced by entering data and taking that path. The claim that first-time users miss the Back action is a hypothesis until supported by evidence about those users. Predicted attention maps, simulated personas, and generated user responses can suggest what to test. Use direct observations or authorized research to establish actual behavior.

Use the [audit report format](audit.md#4-reconcile-the-plan-and-report) to record evidence kinds. When the evidence supports only a hypothesis or a request for research, keep the audit check unverified and state what would verify it.

## Plan the inquiry

1. **Name the decision.** Write the unresolved question, affected task and audience, and the observation that would change your recommendation. Define how success or failure will be judged before collecting new evidence.
2. **Match the method.** Observe representative people doing the task to locate friction and learn how it arises. Use interviews to understand expectations and past behavior. Use authorized analytics or a structured test when the question is how often a measurable event occurs, which paths users take, or whether outcomes differ between groups.
3. **Collect respectful evidence.** Explain the purpose, participation, and use of the data. Obtain consent for participation and recording as applicable. Use test accounts and realistic sample data for sensitive tasks. Collect only the details needed and use redacted or aggregated notes in the report. Follow project access and retention rules.
4. **Compare sources.** Use more than one kind of evidence when a decision depends on both prevalence and cause. For example, combine completion and recovery counts with observed task attempts. Look for conflicting results and report what each source covers. A frequency measurement alone establishes how often an event happened under its measurement rules.
5. **Decide and recheck.** Apply the agreed decision criterion. Record any uncertainty that could change the decision. Measure the same task again under comparable conditions after a change.

### Neutral sessions

Present a goal in the participant's own terms and let them choose the route. Ask open questions, such as “What did you expect to happen here?” Prefer a recent real example when asking about past behavior. Give the participant time to finish. Ask them to clarify in their own words. Record observed actions and participant statements separately from interpretations. Record any help given before completion.

### Metrics and limits

Name the metric, event or task definition, denominator, time window, and population. Report sample size and exclusions, especially when attempts were lost, stopped, or assisted. Compare like conditions when choosing a baseline. State selection, instrumentation, or coverage limits. Describe uncertainty and alternative explanations when the evidence cannot isolate a cause. Findings from a small study can identify a problem and its circumstances. Estimate population frequency only with evidence that supports that scope.

### Example

In an illustrative search audit, the empty state shows zero projects and places the active filter inside a closed menu. That is **Observed**. With a test account, opening Filters and clearing Archived restores the same query and displays a project. That is **Reproduced**. A first-time user may read the empty state as a missing project. Record that as a **Hypothesis**.

If the decision is whether to surface a filter-clearing action, record **Research needed** and test recovery with representative first-time users. Give each person the task of finding a known project with Archived applied. Record unassisted recovery among all eligible task attempts and note how people interpret the empty message. Compare the current layout with the proposed layout under the same conditions. Agree on the minimum improvement worth shipping and confirm that the proposed action preserves the query.
