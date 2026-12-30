# Interaction controls

## Navigation within a view

### TAB-01 — Selection, focus, and overflow

- **When** — Tabs switch among related panels in the same view.
- **Avoid** — Wrapping a tab strip where the selected indicator becomes ambiguous, hiding more tabs with no overflow cue, or running a slow request every time an arrow key moves focus.
- **Do** — Keep the active tab in view and distinguish selection from keyboard focus. Allow horizontal scrolling with a visible overflow cue, or provide a labeled compact selector when the strip no longer fits. Keep one tab in the tab order. Support arrow keys within the strip, Home and End to reach its ends, and Tab to leave the group. If panel activation is slow, use Enter or Space to activate the focused tab. Keep surrounding controls stable while the panel loads.
  - **Indicator and panel transitions** — When a transition helps users follow the switch, coordinate the indicator and panel from the same selected tab. Show the selected panel's loading state when its content is pending. Keep outgoing content out of focus and hide it from assistive technology once inactive. Resolve rapid switches to the latest selection. Apply SCREEN-08 for reduced motion and interruption.
- **Verify** — Open the last tab on a narrow screen with long labels. Traverse the strip by keyboard, activate a slow panel, and quickly switch again. Check that the visible indicator, keyboard focus, exposed selection, and displayed panel reflect their intended states during and after the change. Repeat with reduced motion.

### PAGE-01 — Position, loading, and return

- **When** — Users browse a paged list or load additional results in batches.
- **Avoid** — Displaying only unlabeled arrows, shifting rows under a user as they load, or appending indefinitely above a footer users need.
- **Do** — Show the current page and total when known, or the loaded count and whether more results are available. Use a clear Load more action when users need a stopping point or access to the footer. Keep existing rows in place while loading and show a clear end state. For shareable lists, put the page or stable cursor in the URL. On return from a detail view, restore both the loaded items and the previously opened row when possible. In a numbered results view, show the visible item range and total when these values help users know where they are.
- **Verify** — Open a result several pages deep and go back. Refresh and open a shared page URL. Check pending, failed, and final-page states, including continued access to the footer. Check that the stated range matches the visible rows on a short final page.

### FILTER-01 — Applied values and result updates

- **When** — Filters change which items appear in a result list or grid.
- **Avoid** — Hiding applied values inside a closed filter panel, requiring users to scroll to the top of long results to see or change their filters, or silently reverting filters after refresh. Keep readable results available while they update.
- **Do** — Show removable applied values next to the results. Give each constraint a discoverable removal control when users need to revise one value and keep the rest. Offer Clear all for resetting the group. Check the absence of an individual affordance separately from removability through another supported route. On long result views, keep the filter controls and applied values reachable from the current scroll position. Use available space to choose between persistent controls and a compact trigger that makes active filters apparent and exposes their values. Keep fixed controls clear of content and keyboard focus. Show option counts only if they reflect the current query and other constraints. Keep the previous results visible during a refresh and mark them as updating. If a mobile panel stages multiple changes, distinguish draft values and show the matching count on Apply when it is available. Store shareable filter state in the URL. Keep multi-value filter logic understandable. In a faceted list, reflect whether several values in one group broaden or narrow matches. For an empty result with a known corrective change, offer that change and show its effect when the current data supports a count.
- **Verify** — Apply and remove individual values, including on mobile. Deep in long results, find the active values and revise or clear them without first returning to the top. Check reachability by touch and keyboard where supported. Check that closing the panel does not apply drafts, an older response cannot replace a newer one, and Back and refresh restore the applied state. Combine two values in one group and add a constraint from another. Produce zero results and check the suggested change against the count it actually restores.

### TREE-01 — Hierarchy, expansion, and child loading

- **When** — Users navigate a hierarchy in place, such as a file tree.
- **Avoid** — Making nesting depth ambiguous, blocking the full tree while one branch loads, or losing focus when nodes appear.
- **Do** — Show parent and child relationships with indentation and optional guides. Expose expansion separately from selection. Follow the platform's keyboard conventions to move between visible rows, expand a parent and reach its children. Keep loading and recovery local to the branch. Preserve reachability at deep nesting levels and narrow widths. Use DRAG-01 for nested drop targets.
- **Verify** — Traverse several levels by keyboard, expand a slow branch and open another item while it loads. Collapse a branch with focus inside it and confirm focus returns to the relevant parent. Simulate a failed child load and check branch recovery.

## Menus and commands

### PICKER-01 — Option menus that fit and stay usable

- **When** — A compact picker opens a list of options from a trigger.
- **Avoid** — Clipping options at the edge, closing after each multi-select choice, or disabling an option without explaining how to make it available.
- **Do** — Give the trigger a label and visible open state. Use native selection when it meets the requirements. For custom popups, flip or resize within the viewport and allow the options to scroll. Support keyboard movement, selection and Escape, and restore focus to the trigger. Offer filtering for long or hard-to-scan lists. Keep a multi-select open while users choose and expose the selected count. Explain prerequisites for unavailable choices in accessible text. On open and reopen, make the current selection easy to find. For a single selected item, bring it into view when it exists in the current list. For multiple selections or an item outside the current results, expose selected values in a summary or offer a way to reveal them. Keep selected state distinct from focus. Preserve the user's reading position during interaction unless moving it is needed to keep the focused option visible.
- **Verify** — Open near every viewport edge, at increased zoom and with the on-screen keyboard visible. Find a long-list option by typing, select several values, then dismiss and reopen using the keyboard. Repeat with a selection deep in the list and with an applied query. Confirm that users can see or reach the selected value and that scrolling to it keeps the rest of the task usable.

### COMMAND-01 — Searchable commands and execution feedback

- **When** — A command palette combines actions, pages, or recent items.
- **Avoid** — Mixing indistinguishable commands and destinations, running a different item after results reorder, or requiring a shortcut just to open the palette.
- **Do** — Provide a visible entry and focus the query on open. Group by intent where helpful and identify the matching text or context. Keep the active row visible and predictable during updates. Use SHORTCUT-01 to show supported shortcuts. Use arrow keys to move, Enter to run, and Escape to dismiss. Acknowledge slow execution or failure and preserve the query on recoverable errors.
- **Verify** — Open by pointer and keyboard, type quickly across a delayed result update, and run the highlighted command. Check recovery from a failed action and focus restoration on close.

### MENU-01 — Context actions and submenu navigation

- **When** — Actions apply to the particular object or row a user invokes.
- **Avoid** — Clipping the menu, listing unrelated actions together, or requiring right-click for a necessary action.
- **Do** — Place actions near the target and reposition the menu within the available bounds. Group actions by purpose and use meaningful labels in a predictable order. Place frequent actions where users can scan for them. Separate risky actions where the distinction prevents mistakes. Align equivalent label starts and keep any shortcut or submenu indicator in a predictable place. Use icons or separators where they help users distinguish roles. Supply an accessible trigger for keyboard and touch. For nested menus, keep the submenu open while the pointer moves diagonally toward it. Support arrow keys and appropriate typeahead. Close the innermost submenu on Escape and restore focus to its parent.
- **Verify** — Open near each edge. Locate a frequent action and a risky action in a populated menu, including long labels. Reach the same action by touch, keyboard and pointer. Move diagonally into a submenu and dismiss each level by keyboard.

### GROUP-01 — Expanding a group of actions

- **When** — A collapsed toolbar or action group reveals additional controls in place or in a temporary overlay.
- **Avoid** — Revealing actions only on hover, covering a required control or focused item, or losing focus when an open group collapses.
- **Do** — Use a named trigger and expose its expanded state. Keep the trigger available to collapse the group. For inline expansion, keep new actions in the expected reading and keyboard order. For a temporary overlay, keep the panel and its actions within the usable viewport. Provide Escape and safe outside dismissal where appropriate. Restore focus to the trigger or its logical replacement when focus would otherwise be lost. Keep background controls reachable for nonmodal groups. Apply MOTION-02 when the trigger or navigation surface morphs. When a floating action expands into several actions, place the actions close enough to read as a group. Name them and give them separate hit areas. Keep the original trigger identifiable and avoid covering task controls with the open group. Use DIALOG-01 for blocking overlays and MENU-01 for menu behavior.
- **Verify** — Open at constrained sizes, traverse the actions with keyboard, and activate an intended action by touch. Close using the trigger and each supported dismissal path. Check focus, neighboring controls, and behavior when a second overlay opens. For floating actions, verify grouping and access with the keyboard or software keyboard in use where applicable. If it animates, repeat with reduced motion.

### TOOLTIP-01 — Optional help that stays readable

- **When** — A control needs a short supplementary hint.
- **Avoid** — Hiding required instructions or errors in hover-only text, flashing tips during pointer travel, or putting actions inside a tooltip.
- **Do** — Provide required information directly. Show the hint on focus and after a short delay on hover. Choose a delay that filters out pointer travel and still serves a deliberate pause. Cancel pending display when the pointer leaves. A shorter delay between related controls can help users compare them after the first tip appears. Position it beside its trigger, flip or shift it at an edge, and allow the pointer to move onto it without losing it. Keep it available while focus or hover remains and support Escape. Use a separate help control when touch users need the same detail. Use a popover for interactive help.
- **Verify** — Open by keyboard and hover, move onto the tooltip, and dismiss with Escape. Move quickly across a toolbar, then pause on a control. Check that only the intended hint appears and that a pending hint never follows the pointer to another control. Check narrow edges and enlarged text. Confirm that all required information remains available on touch.

### SHORTCUT-01 — Discoverable and working shortcuts

- **When** — An action has a supported keyboard shortcut that repeat users can benefit from learning.
- **Avoid** — Advertising an unbound shortcut, showing keys for the wrong platform, or requiring users to remember a shortcut to perform the action.
- **Do** — Show the working shortcut next to its action in a menu, command palette, or tooltip available on focus. Use the current platform's key names and show the active binding if users can change it. Keep the labeled action available without the shortcut. Respect the editing context and avoid overriding system or assistive technology commands.
- **Verify** — Find the hint and run the shortcut in its intended context. Check that it activates the same action as the visible control. Test while typing in an applicable field and after changing the binding if supported. Confirm the hint remains accurate and the normal action works on touch.

## Editing and persistence

### EDIT-01 — Inline editing and commit behavior

- **When** — Users edit a small value while keeping surrounding content in view.
- **Avoid** — Making editable text discoverable only by hover, shifting nearby content on edit, or discarding a draft after a failed save.
- **Do** — Provide a visible edit affordance or an explicit edit mode. Match the read and edit states in size and position where possible. Use Enter to commit a single-line value and Escape to cancel. Make click-away behavior predictable. Require an explicit save when accidental edits carry meaningful consequences. On failure, retain the draft and give a retry or correction.
- **Verify** — Edit and cancel by keyboard, then save by pointer. Try clicking away and simulate a rejected edit. Check the error, saved value, retained draft and focus.

### EDIT-02 — Temporary live preview

- **When** — Users can see the effect of a proposed edit or choice before committing it.
- **Avoid** — Treating a preview as a saved change or leaving the preview in effect after cancellation.
- **Do** — Make the temporary state clear while showing the effect in context. Provide a clear action to apply or save the change. Let users cancel and restore the last committed value and its visible effect. When users dismiss the preview without applying it, restore the committed state or clearly retain the proposal as a draft they can revisit.
- **Verify** — Preview a different value and confirm that the persisted result remains unchanged. Cancel and check that the old value and its effect return. Try dismissing without applying. Then preview and apply a change, reopen the editor, and confirm that the new value persists.

### SAVE-01 — Autosave status and draft protection

- **When** — Edits save in the background without an explicit Save action.
- **Avoid** — Reporting Saved before persistence succeeds, writing every keystroke, or overwriting a newer edit with a stale response.
- **Do** — Save after a short typing pause. Distinguish pending edits, saving, saved, offline and failed states as applicable. Retain drafts during retry and reconnect. When offline editing is supported, save pending changes locally and distinguish local retention from server sync. Detect concurrent changes and merge safely or surface the conflict. Warn on exit only when changes could be lost.
- **Verify** — Type during a slow save, disconnect and reconnect, and edit the same record in two sessions. Confirm the final persisted text and status after reopening.

### SETTING-01 — Scope, effects, and reset

- **When** — Users configure personal, workspace or device preferences.
- **Avoid** — Making shared and personal settings look interchangeable, concealing restart or delayed effects, or requiring a reset of every preference to undo one change.
- **Do** — Show who or what each setting affects and when it takes effect. Put important consequences next to the control before activation. Group by user task and make large settings areas searchable with links to results. Where defaults are meaningful, show changed values and allow a local reset. Explain restrictions on settings controlled by an administrator.
- **Verify** — Find a setting by its purpose, change it at the intended scope, then reset it. Check save feedback, permissions and any delayed effect.

### COPY-01 — Clipboard content and confirmation

- **When** — A button copies a specific value to the clipboard.
- **Avoid** — Showing success before the write completes or copying presentation characters that break the value when pasted.
- **Do** — Name the value being copied when the target is unclear. Copy the intended string, including any meaningful line breaks. On success, show a brief visible confirmation and announce it without moving focus. On failure, explain the problem and offer manual copying when possible. Reset brief confirmation so a subsequent successful copy can show a fresh result. Keep the action usable while confirmation is visible.
- **Verify** — Paste the copied value into its intended destination, repeat the action, and simulate denied clipboard access. Confirm that only a successful write announces success. Repeat the copy before and after the previous confirmation expires.

## Pointer and touch interactions

### HOVER-01 — Actions available across input methods

- **When** — Pointer hover reveals content or controls in a card, list item, or toolbar.
- **Avoid** — Requiring a simulated first hover tap, hiding the main action on touch, or exposing invisible controls in the keyboard sequence.
- **Do** — Keep essential actions visible or available from a persistent named trigger. Treat hover as an enhancement for devices that support it. Reveal relevant controls on keyboard focus as well, without repositioning the item. On touch, provide a visible tap control or a named overflow trigger for the same actions and meaningful information. Use the same outcome and state feedback across inputs.
  - **Avatar stack** — If fanning out overlapping avatars helps distinguish people, expand within reserved space or in an overlay clear of nearby controls. Keep the pointer region stable so the expansion stays open as users move across it. Make names and any actions available from a focusable control that also works on touch.
  - **Stable targets during motion** — Keep the hit area anchored if the icon, fill, or text follows the pointer or animates on hover. Keep the original target clickable while moving into it and near each edge. Keep the visual effect clear of adjacent targets and preserve activation with reduced motion.
  - **Preview in another region** — Keep the preview synchronized with the indicated row across pointer, focus, and an explicit touch control. Distinguish a temporary preview from the committed selection. When the preview ends, restore the selected item or the previous default. Discard stale responses for previews that load remotely. If the preview contains actions, offer a named way to enter and close it. Keep hidden actions out of the focus order.
  - **Sibling hover** — When hover emphasizes one item, keep neighboring labels, states, and focus indicators readable and neighboring actions reachable. Use a local cue on the active item when dimming the group would reduce contrast needed to compare choices.
- **Verify** — Use a coarse pointer, then a keyboard, then a mouse. Confirm that the first intentional tap works and no control disappears while it has focus. Compare each meaningful hover reveal with its touch and keyboard paths, including on devices that support both touch and a pointer. For an avatar stack, move between expanded avatars and tab through any controls. Check names and actions with touch and check adjacent targets during expansion. Approach an animated control from multiple sides, pause near an edge, and check that the original position and neighboring controls stay usable during and after the effect. Measure equivalent labels in neighboring items before and during hover on each supported surface. Traverse several rows quickly, including with slow preview responses. Check that the visible preview belongs to the indicated row and restores the committed state on exit. Repeat with focus and touch.

### SPLIT-01 — Resizing and reopening panes

- **When** — A movable divider controls the width of adjacent panes.
- **Avoid** — Making a thin decorative line the full hit target, permitting unusably narrow slivers, or restoring a saved width that clips the current viewport.
- **Do** — Give the divider a larger interaction area, a resize cursor, and an accessible name and value. Clamp widths to usable bounds. Keep dragging active when the pointer leaves the handle. If collapsing is available, provide a clear reopen control and restore the last usable width. Support keyboard resize increments and adapt persisted widths to the available window. Keep resize feedback active when the pointer crosses embedded content or selectable text. Release any temporary pointer capture or interception on completion or cancellation.
- **Verify** — Drag beyond both bounds, cancel a drag, resize by keyboard, collapse and reopen, then reload at a smaller width. Drag across an embedded frame or selectable text where present. Interrupt the drag and confirm that inputs and normal pointer feedback are restored.

### SWIPE-01 — Reveal, commit, and recover

- **When** — A horizontal swipe reveals a row action or changes the displayed content.
- **Avoid** — Firing an action during a tentative reveal, triggering actions during vertical scrolling, or assigning irreversible operations to an unconfirmed gesture.
- **Do** — Use a short gesture to reveal labeled actions and a clearly signaled longer threshold only for safe or reversible actions. Commit on release. Keep direction consistent with the product and its platform. Make every action available from a visible control or menu. Supply undo after a reversible full swipe.
  - **Stretching actions** — An action surface can stretch as the row follows the finger to show how much is revealed. Keep labels readable, actions distinct, and the commit cue tied to the actual threshold. Snap to usable targets when the user leaves actions open. Close the reveal on cancellation.
  - **Content browsing** — Provide labeled previous and next controls or another equivalent path. Keep tentative movement separate from committed selection. Canceling the gesture restores the current item, its position, and its available actions. Ensure a diagonal or vertical scroll keeps its expected destination. Apply GALLERY-01 for keyboard selection in a carousel.
- **Verify** — Scroll diagonally, release below the commit threshold, cross it then retreat, and commit deliberately. Interrupt the gesture and verify no action fires. Check the label and target of each revealed action after release. Check the equivalent menu action and undo. Browse forward and back without swiping. Cancel a partial swipe after starting to read an item and check that its place and selection remain available.

### DRAG-01 — Drop preview and equivalent actions

- **When** — Users drag items to reorder, group, or move them.
- **Avoid** — Making users guess the target, shifting the destination at release, or requiring drag as the only way to move an item.
- **Do** — Signal pickup and show the intended destination before release. In ordered lists, indicate the insertion position and reserve space when it prevents a jump. Mark unavailable targets with a reason. Provide cancellation and a keyboard-accessible Move or reorder action. After a reversible move, offer undo with the item and destination identified.
  - **Lift and insertion gap** — A lifted row can follow the pointer while a gap moves between valid insertion positions. Move the gap when the intended index changes and keep it stable while the pointer pauses. Commit only when the pointer releases over the valid position shown in the preview. On cancellation, restore the original order and focus.
  - **Nested drop targets** — When users can move items into collapsed groups, consider revealing valid child destinations after a deliberate hover. Preserve a usable cancel path and offer the same destinations in a Move control.
- **Verify** — Reorder a long list, move between groups, cancel, and attempt an invalid drop. If the gap moves, reverse direction across rows and pause near a boundary. Check that the drop matches the preview and a canceled drag restores the order. Use the equivalent action by keyboard and confirm that ordering and focus stay correct. Pass quickly across a collapsed target, then pause over it and choose a nested destination. Repeat with the equivalent Move control.

### REFRESH-01 — Pull threshold and stable results

- **When** — A touch list supports pull-to-refresh at its top edge.
- **Avoid** — Reloading on a short pull, clearing existing rows during refresh, or inserting new items so that the visible row jumps.
- **Do** — Show pull progress and indicate the threshold before release. Trigger only after release past the threshold and ignore repeat gestures while a refresh is pending. Keep existing content available and preserve the current reading position, or offer a way to reveal new items when they arrive above it. Provide an explicit refresh action where refresh is needed.
- **Verify** — Release on both sides of the threshold. Simulate slow refresh, repeated pulls, and failure. Confirm that existing results remain accessible and the explicit action has matching feedback.
