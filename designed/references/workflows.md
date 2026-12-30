# Workflow checks

Choose the sections that match the task. Use simulated failures, test accounts and sandbox transactions for checks that would change real data. Use [Commerce](commerce.md) for shopping, checkout, payments, and billing. For native navigation, modal presentation, permissions, and system pickers or sharing, also use [Platform checks](platforms.md).

## First use and interruptions

### ONBOARD-01 — Reach a useful first result

- **When** — A new user must set up a product or grant access.
- **Avoid** — A tour before the first task, permission prompts without context or invented progress.
- **Do** — Ask only for information needed for the next useful result. Demonstrate the first action at its control. Request access when the feature needs it and explain why. Let users skip optional setup and resume with completed steps intact. Honor a refusal for the scope offered. If a user declines an optional prompt, keep the current task available. When they choose an explicit persistent refusal, stop prompting and let them change the choice through an available control. When the product can support it, let people preview or try the first useful task before asking them to create an account. Explain which step needs an account and retain the trial work when users sign up within the permitted draft scope.
  - **Permission recovery** — Show how the requested access serves the current action. After denial, keep the affected feature discoverable with an explanation and an available permission settings route where supported. Keep unrelated features usable.
  - **Persistent entry actions** — When introductory panels share entry actions such as sign-in or registration, keep the actions in a stable region across steps at the same viewport. Keep meaning, order, and focus predictable when panels change. Fit long labels and safe areas before fixing button positions. Apply SCREEN-04 if the introduction places text or actions over video.
- **Verify** — Start fresh, decline permission, skip a step and return. Check that available features still work and completed work stays complete. Advance and go back at the same viewport. Compare the placement, names, focus, and reachability of persistent entry actions, including with enlarged text. After denial, open the available settings route and return to the task. Confirm that the displayed permission state and available action agree. Decline optional access or an offer, continue the task, and revisit the triggering context. Check that any persistent refusal survives reopening. Try the first task while signed out. Continue through account creation and check that eligible work and task context carry over.

### DIALOG-01 — Choose and dismiss a layer

- **When** — A secondary task opens over a page.
- **Avoid** — Blocking information needed to decide, stacking dialogs, hiding the exit over an image or discarding a draft on an accidental outside click.
- **Do** — Keep relevant context visible in a nonmodal panel for reference work. For a blocking choice, name the action and object, move focus inside, contain it and restore it on exit. Give a visible close or cancel control. Route Escape, swipe and any backdrop dismissal through the same unsaved-change check. Prefer steps within one layer.
  - **Compact presentation** — When a desktop dialog is cramped on mobile, consider the platform’s sheet or full-screen presentation. Let the header wrap. Reserve space for a visible close control, with a separate header row if it would overlap a long title. Keep primary actions reachable as content grows. Apply TOUCH-01 to frequent actions.
  - **Long sheets** — Give a long list one clear scroll region. Keep the heading and the close control visible and usable as content moves. Reserve room so pinned controls leave enough space for options and visible focus. Apply PICKER-01 to reopening selection lists.
  - **Current state and actions** — Resolve the latest state when reopening a panel and update it if the state changes while open. Show only actions valid for that state, or explain a disabled action when its absence would confuse users. An inactive sleep timer can offer durations. An active timer can show the remaining time and offer cancellation. If the current action disappears, move focus to a logical control or status within the same panel.
- **Verify** — Open the dialog on the smallest supported screen with the longest supported title and enlarged text. Test the short-height and keyboard states. Confirm that the title and close target stay distinct and the primary action remains reachable. Try each supported exit with clean and dirty content. Tab in both directions. Check that the keyboard leaves actions reachable on a narrow display and that canceling discard retains input. Scroll a populated sheet to the end and back. Check the heading, exit, list choices, and focus. Open, start, close, and reopen an operation panel, then check cancellation and completion while it is open.

### FEEDBACK-01 — Match the message to its duration

- **When** — An action or ongoing condition needs a notification.
- **Avoid** — A disappearing error that blocks progress, multiple alerts for one event or a toast over the next control.
- **Do** — Place actionable failures beside the affected item. Keep service-wide conditions visible while relevant. Reserve a toast for a brief, nonblocking outcome. Announce it without moving focus, pause dismissal on hover or focus and group bursts. Keep critical actions available after the toast leaves.
  - **Adaptive banners** — Let a banner's title and message wrap. Keep its named actions within the banner and preserve their reading order. When message and actions cannot share a row, put the actions below the message and retain a reachable close or dismiss control when supported.
  - **Toast stack** — A compact stack can show the latest notice and a count. Use a labeled control to expand it and collapse it. Keep earlier notices reachable while relevant. If more notices arrive during expansion or reading, hold the current notice and its actions in position. Keep the expanded surface clear of the next task control.
- **Verify** — Trigger several updates while typing and while using a screen reader. Check reading time, focus, reachability and recovery after dismissal. Test banners with long copy and action labels at the smallest supported width and with enlarged text. Confirm each action stays visible and reachable after reflow. Send another burst while a stack is expanding and again while an earlier notice has focus. Check that new notices are accounted for and the user can finish reading or acting on the current one.

### FEEDBACK-02 — Reconcile an optimistic change

- **When** — The interface reflects a reversible action before the server responds.
- **Avoid** — Premature success for a charge or permanent deletion, silent rollback or a late response overwriting a newer choice.
- **Do** — Use immediate local changes for low-risk actions with reliable recovery. Indicate pending work when a delay matters. Reconcile with the latest confirmed state. On rejection, restore the correct value, explain the failure and offer a safe retry. Promise offline delivery only for durable queued work. Keep optional reaction animation local and brief. Keep the affected content and nearby controls visible and usable. Let the selected state and any count communicate the current outcome after the effect ends. Preserve this feedback with reduced motion.
- **Verify** — Toggle twice, reverse response order, reject a request and reconnect. Compare the visible state with the saved result after reload. For an animated reaction, check that rapid reversal settles to the latest choice, that the effect does not block another action, and that reduced motion keeps the same state feedback.

## Files and collaboration

### UPLOAD-01 — Select and validate files

- **When** — Users choose, drop or paste files.
- **Avoid** — Hiding file limits until transfer ends or requiring drag as the only input.
- **Do** — Put supported formats, size and count limits at the picker. Show whether a drop is accepted. Provide a keyboard-accessible browse action. Check known restrictions before sending, retain server validation and identify the file by name, size and preview where appropriate.
- **Verify** — Try a valid file, a file just over the limit, a wrong type and a mixed batch. Check rejection reasons and whether valid files remain selectable.

### UPLOAD-02 — Recover one transfer at a time

- **When** — Files transfer asynchronously or in batches.
- **Avoid** — Transferring successful files again after a failure or calling a transferred file ready while processing continues.
- **Do** — Give each file a state, measured progress when available, and applicable cancel or retry actions. Keep a retrievable progress view during background work and report the final result using LOAD-03. Offer retry or resume for a recoverable interruption. Explain when users need to select a file again, fix its format or size, or request access. Keep successful files available.
- **Verify** — Complete one file, interrupt another near completion, and reject a third for a file restriction. Check the count and cause for each final outcome. Retry only the interrupted file and replace the rejected file. Confirm successful files appear once and the actions match the remaining failures.

### SHARE-01 — Link access and named recipients

- **When** — Sharing can invite people or broaden access through a link.
- **Avoid** — Making a private object public by copying its link or presenting a pending invitation as active access.
- **Do** — Separate named recipients and link scope. Explain what each role permits and who can open the link. Make broader access an explicit choice. Report copying separately from granting access. Show effective access and who can change it. Where a role is fixed or inherited, explain its source and offer an available management route.
- **Verify** — Copy a restricted link, change scope and revoke it in a test workspace. Check effective access as an invited viewer and an unrelated visitor. Inspect a fixed or inherited role and confirm that the explanation matches effective access and available actions.

### MEMBER-01 — Invitations and ownership

- **When** — Teams invite, change roles or remove members.
- **Avoid** — Ambiguous role names, surprise seat limits or removing the last owner without a successor.
- **Do** — Show available seats and relevant costs near Invite. Distinguish pending invitations with age, resend and revoke actions where supported. Explain sensitive capabilities and what happens to owned work before removal. Require a valid ownership transfer where necessary. Distinguish expired invitations from invitations that can still be accepted. Use recent activity only when it helps administrators manage seats, and label unavailable activity explicitly.
- **Verify** — Try a full workspace, an expired invite and removal of the sole owner. Check membership, seat usage and retained work after each supported action. Compare pending and expired invitations, their actions, and their effect on seat use.

### PRESENCE-01 — Shared presence and editing scope

- **When** — Collaborators can work in the same document or canvas at once.
- **Avoid** — Identifying collaborators by color alone, implying a remote pointer is live after updates stop, or letting follow mode override local navigation without a visible exit.
- **Do** — Pair presence cues with names and distinguish viewing from an edit or lock that affects others. Show who holds an active lock and the available next action. If following is supported, identify the followed collaborator, make the mode explicit, and keep a visible way to stop. Use SAVE-01 for conflicting edits.
- **Verify** — Join the same item from two test accounts. Identify who is present, encounter an edit conflict or lock where supported, and check what happens when the other account disconnects. Start and exit follow mode, then verify that local navigation works.

### BOARD-01 — Status boards and work limits

- **When** — A board organizes work into status columns or swimlanes.
- **Avoid** — Hiding item counts, presenting a warning limit as a hard block, or compressing lanes until users lose their status context.
- **Do** — Keep each status, count, and applicable capacity visible. Explain whether reaching a limit warns or blocks. Keep rejected moves in their original status and explain how to proceed. Preserve reachable status groups and labeled counts in compact layouts. Group by a second dimension only when users need it to track work.
- **Verify** — Move an item into a lane near its limit, then attempt the next move. Check whether the result matches the stated policy and counts. On a narrow window, locate a collapsed or offscreen status and move an item using the equivalent DRAG-01 action.

## Messaging and live status

### INBOX-01 — Rows that support triage

- **When** — Users scan a conversation list, inbox, activity feed, or similar queue to decide which item to open.
- **Avoid** — Rows that look interchangeable, show stale previews, or use the same highlight for unread, selected, and focused states.
- **Do** — Lead with the person, subject, or event that identifies the item. Provide a short preview of the latest relevant content or event when it helps users decide. Keep timestamps in a predictable place, with enough date context for older items. Give unread or unseen state a cue beyond color and keep it distinct from selection and focus. Use SCREEN-01 for row anchors and BADGE-01 when a count or badge is useful.
  - **Conversation rows** — Make the row read as a thread. Pair the participant or conversation title with the latest relevant message, a timestamp, and any state that affects triage, such as an unread or unsent message. Keep these details consistent with the underlying conversation. Use SCREEN-05 for visual anchors and AVATAR-01 for identity.
- **Verify** — Find a recent unread item and an older item among similar senders or subjects. Check long previews, missing images, and timestamps across date boundaries. Open one item and return. Check that the preview, order, unread state, and focus reflect what actually happened.

### CHAT-01 — Reading position and delivery

- **When** — Messages arrive while a person reads a thread or sends a reply.
- **Avoid** — Jumping away from older messages, concealing a send failure or treating a local echo as delivery.
- **Do** — Follow new messages only when already at the end. Otherwise preserve the reading anchor and offer a new-message count that moves to the latest item. Group consecutive messages where authorship remains clear. Make exact times available without hover. Keep failure and retry next to the affected message. Keep authorship clear through alignment or persistent accessible sender cues. Group nearby timestamps when grouping preserves the exact send time. If showing a typing indicator, use current typing activity and clear stale indications independently of whether a message arrives.
- **Verify** — Load older history as a reply arrives. Check the anchor, jump to latest, then retry one failed message and check for duplicates. Compare the exact time within a message group. Stop typing, disconnect, and reconnect without sending. Check that the indicator clears without changing delivery status.

### COMPOSE-01 — Draft, attachments and streaming

- **When** — A composer accepts multiline text, attachments or a request that streams a response.
- **Avoid** — Moving Send out of reach as the field grows, silently omitting an unfinished attachment or continuing to display output after a confirmed stop.
- **Do** — Grow the field to a limit, then scroll its contents. Keep actions stable and explain any attachment that blocks sending. Preserve the draft on failure. During streaming, offer Stop when supported and identify the partial result after interruption.
- **Verify** — Paste a long draft, attach a failing file and try sending. Stop a test response midway and check that later fragments cannot appear in a new response.

### VOICE-01 — Recording intent

- **When** — Users record audio for a message.
- **Avoid** — Ambiguous release-to-send behavior or requiring a sustained press for every recording.
- **Do** — Indicate microphone activity and elapsed time. Explain what release will do before and after crossing a cancel threshold. Offer accessible start, stop and discard controls. When recording can be locked, expose the locked state and how to finish. Tell users when the microphone is muted or input is unavailable during recording. If a reliable silence check helps, make it a prompt users can recover from without discarding the draft.
- **Verify** — Deny access, interrupt recording, reverse a cancel gesture and stop hands-free. Verify the intended draft or discard outcome without sending live messages. Mute the input during a test recording and check that the user can identify the problem and resume or discard intentionally.

### TRACK-01 — Estimated delivery and stale updates

- **When** — An order or service progresses through several externally reported stages.
- **Avoid** — A falsely precise arrival time, an animated position without fresh location data or a status that conceals delays.
- **Do** — Distinguish completed, current and upcoming stages. Show an estimate or range supported by the data. Indicate when tracking last updated, explain material changes and keep relevant help or order details reachable without the map. Where the handoff depends on recognizing a person or vehicle, show the relevant verified details when available. Show the active delivery instructions and an edit route while changes are accepted. Explain when those instructions are no longer editable. Make the next useful action specific to the current stage. For example, offer an instruction edit while accepted, issue reporting when a handoff fails, and receipt or support after completion. Offer actions the order can still accept and explain cutoffs when they affect the user’s plan.
- **Verify** — Simulate delayed delivery, lost updates and completion. Check that stale data is identified and the final state matches the order record. Change delivery instructions before cutoff and compare the visible version with the saved order. After cutoff, check that users can still read the instructions and find help. Verify the action and its result for each material stage, including a delay or failed delivery when supported.
