# UX research and evidence

Use this guide when recording UX evidence or deciding what a review should test next. Record the strongest evidence the audit actually has for each claim. Describe the view, task, input, and conditions where they affect the result.

## Evidence and report status

| Evidence | Meaning | How to report it |
|---|---|---|
| **Observed** | A direct observation from the available interface, screenshot, recording, measurement, or authorized research data. | Say exactly what is visible or recorded. Scope the claim to the source and conditions. |
| **Reproduced** | A result reached by carrying out specified steps in the test environment. | Include the starting condition, actions, outcome, and applicable platform, size, or version. State how many attempts produced the result when relevant. |
| **Hypothesis** | A plausible explanation or user effect inferred from incomplete evidence. | State what you expect to see, the people or tasks concerned, and what evidence could support or challenge it. Keep it outside numbered findings. |
| **Research needed** | A decision depends on evidence the audit cannot obtain. | Name the missing evidence, an appropriate method, and which decision it would inform. Mark any corresponding audit check unverified. |

A visible overlap can be observed in a screenshot. A form that loses data after Back is reproduced by entering data and taking that path. The claim that first-time users miss the Back action is a hypothesis until supported by evidence about those users. Predicted attention maps, simulated personas, and generated user responses can suggest what to test. Use direct observations or authorized research to establish actual behavior. An agent can exercise a prototype or a scripted path and reveal reproducible interface behavior. Record that run as a synthetic test. Use sessions with representative people to assess whether people discover the path, understand it, or choose it independently.

Use the [audit report format](audit.md#4-reconcile-the-plan-and-report) to record evidence kinds. When the evidence supports only a hypothesis or a request for research, keep the audit check unverified and state what would verify it.

## Plan the inquiry

1. **Name the decision.** Write the unresolved question, affected task and audience, and the observation that would change your recommendation. Record the user segment, the user problem, and the product outcome the change should affect. Define how success or failure will be judged before collecting new evidence. Where an outcome is measurable, record its current baseline and plan to compare it with the same measure after the change.
2. **Match the method.** Observe representative people doing the task to locate friction and learn how it arises. Use interviews to understand expectations and past behavior. Use authorized analytics or a structured test when the question is how often a measurable event occurs, which paths users take, or whether outcomes differ between groups.
3. **Collect respectful evidence.** Explain the purpose, participation, and use of the data. Obtain consent for participation and recording as applicable. Use test accounts and realistic sample data for sensitive tasks. Collect only the details needed and use redacted or aggregated notes in the report. Follow project access and retention rules.
4. **Compare sources.** Use more than one kind of evidence when a decision depends on both prevalence and cause. For example, combine completion and recovery counts with observed task attempts. Look for conflicting results and report what each source covers. A frequency measurement alone establishes how often an event happened under its measurement rules.
5. **Decide and recheck.** Apply the agreed decision criterion. Record any uncertainty that could change the decision. Measure the same task again under comparable conditions after a change.

### Recruit for the decision

Define who can give evidence about the target task and document how participants were recruited. Use communities, referrals, or survey follow-up only when those routes reach the intended participants. Invite survey respondents to opt in separately for contact. Record where recruitment favors a subgroup and which intended perspectives are missing.

### Neutral sessions

Present a goal in the participant's own terms and let them choose the route. Ask open questions, such as “What did you expect to happen here?” Prefer a recent real example when asking about past behavior. Give the participant time to finish. Ask them to clarify in their own words. Record observed actions and participant statements separately from interpretations. Record any help given before completion. Prepare equipment and consent materials in advance. Note reactions in neutral language and make space for pauses or disagreement.

### Reduce bias in interviews and task tests

Explain the session and confirm consent. Ask about a recent example to establish context. Give the participant a realistic task and follow up on their choices before closing with an open invitation to add anything. Tell participants the session evaluates the interface. Give them room to act and record any prompt, assistance, or change of behavior relevant to the observation. Ask what they did or expected and make it easy to report confusion, dissatisfaction, or a workaround. This helps reduce observer effects and socially desirable answers.

Write your assumptions and the evidence that would challenge them before the session. Preserve surprising or contradictory observations. Review the same notes with a second team member when an interpretation materially affects a decision.

### Synthesize observations into themes

Capture one observation per note with its task, conditions, and anonymized evidence ID. Group related notes by patterns that emerge in the data. Name each group by the user goal or problem it captures. Keep exceptions and competing explanations visible. Trace each conclusion back to its notes. Prioritize themes by impact and supported frequency within the sample. A cluster of notes may come from one attempted task or participant, so count distinct observations using the unit defined for that study. Debrief and organize notes soon after each session. For a large study, synthesize in phases or by the segments relevant to the decision. Compare segment findings under common task definitions and preserve evidence that crosses groups or disagrees with the emerging themes.

### Test the order of decision content

1. Ask representative users about a recent decision. Record what prompted it, what made them hesitate, and what evidence resolved each doubt.
2. Map each motivation and doubt to the evidence users sought. Mark proposed links as hypotheses wherever observations or participant accounts do not support them.
3. Give users a realistic decision task with the current and proposed page orders. Keep copy and evidence comparable when testing order alone. Record when users understand the offer, what they search for or revisit, and which evidence they use before choosing a next step. Revise the order with [SCREEN-01](screen.md#screen-01--hierarchy-and-composition) where the test shows an unresolved doubt or a late answer.

### Represent access needs

Consider permanent, temporary, and situational constraints for the same task. Use these to select conditions for the audit or research, such as operating with one hand, reading at enlarged text size, or following a video with its audio muted. Record the effect of available alternatives. Treat simulated conditions as audit observations and use research with affected people to understand lived experience and workarounds.

### Metrics and limits

Name the metric, event or task definition, denominator, time window, and population. Report sample size and exclusions, especially when attempts were lost, stopped, or assisted. Compare like conditions when choosing a baseline. State selection, instrumentation, or coverage limits. Describe uncertainty and alternative explanations when the evidence cannot isolate a cause. Findings from a small study can identify a problem and its circumstances. Estimate population frequency only with evidence that supports that scope.

### Example

In an illustrative search audit, the empty state shows zero projects and places the active filter inside a closed menu. That is **Observed**. With a test account, opening Filters and clearing Archived restores the same query and displays a project. That is **Reproduced**. A first-time user may read the empty state as a missing project. Record that as a **Hypothesis**.

If the decision is whether to surface a filter-clearing action, record **Research needed** and test recovery with representative first-time users. Give each person the task of finding a known project with Archived applied. Record unassisted recovery among all eligible task attempts and note how people interpret the empty message. Compare the current layout with the proposed layout under the same conditions. Agree on the minimum improvement worth shipping and confirm that the proposed action preserves the query.
