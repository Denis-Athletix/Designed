# Platform checks

Identify who owns the surface and its navigation before judging a convention. Record the OS or browser, available app window or viewport, and supported input methods. Choose the sections that match the task and platform. Use the mapped rule ID for each finding. Apply the [State Coverage Audit](states.md) when the review mode calls for it.

| Surface | Apply |
|---|---|
| Native iPhone app | [Apple foundations](#apple-foundations) and [iOS](#ios). |
| Native iPad app | [Apple foundations](#apple-foundations) and [iPadOS](#ipados), including narrow app windows. |
| Native Mac app | [Apple foundations](#apple-foundations) and [macOS](#macos). |
| Native Android app | [Android foundations](#android-foundations) and [Android window layouts](#android-window-layouts). Add [Android desktop windows](#android-desktop-windows) for desktop windowing and ChromeOS where supported. |
| Website, installed web app, or embedded web content | [Web and hybrid surfaces](#web-and-hybrid-surfaces). For an app shell, also apply the native checks to the OS integration and native controls. |

## Apple foundations

- **Button roles (SCREEN-05, BUTTON-01).** Give the likely primary action prominence when the task has a clear default. Use system cancel and destructive roles where appropriate. Check that Return cannot trigger unintended deletion and that cancellation leaves work intact where promised.

- **Control sizing (TOUCH-01, SCREEN-05).** Start with the recommended default control size of 44 × 44 pt on iOS and iPadOS, and 28 × 28 pt on macOS. For compact controls, check the platform minimums of 28 × 28 pt and 20 × 20 pt respectively. Keep enough separation for reliable selection. Check the usable hit area and neighboring targets. Record points. On Mac, test pointer precision and selection in the context of the standard control and task.
- **System appearance and text (SCREEN-03, SCREEN-04, UX-09).** Use semantic system roles for standard controls and text, including controls placed over custom surfaces. On iOS and iPadOS, test Dynamic Type with an accessibility size. Check that labels wrap or groups reflow as needed. On macOS, check the platform's supported text and display preferences. Repeat a representative task with VoiceOver and check appearance changes that affect it, such as Dark Mode, Increase Contrast, or Reduce Transparency.
- **System handoffs (ONBOARD-01, UPLOAD-01, SHARE-01).** Use system permission controls, file or photo pickers, and the share sheet where the task fits. Open the picker from the action that needs it. Exercise cancellation and applicable denied or limited access. Check which item returns to the task, which data is passed to the destination, and whether the user's draft remains available.

## iOS

- **Navigation stack and destinations (UX-04, NAV-02).** Use tab bars for persistent top-level areas and navigation bars for the current screen and its actions. Use a discoverable Back control in pushed detail and preserve the system's interactive back gesture where the stack supports it. Check tap and gesture paths from a populated detail. Begin and cancel an interactive back gesture and confirm the same item and controls remain available. Check whether switching top-level destinations preserves useful browsing context.
- **Safe areas and keyboard (SCREEN-02, SCREEN-12, UX-10).** Let backgrounds extend under system surfaces where appropriate. Keep essential text and controls usable around the status area, sensor cutout, home indicator, and software keyboard. Check a bottom action and a focused field on a small supported iPhone. Repeat in another supported orientation or with a relevant accessibility text size. Scroll to the last item with bars expanded and keyboard open where applicable.
- **Sheets and exit (DIALOG-01, SAVE-01).** Use a sheet for a bounded task over its parent and a push for related navigation in a stack. Check the initial sheet height and the available space with the keyboard open. For supported resize positions, check reachable content and actions in each. Exercise the visible exit and swipe dismissal with a clean and an edited draft. Confirm that canceling a discard prompt returns to the draft.

## iPadOS

- **Adaptive navigation and selection (NAV-02, SCREEN-02, UX-04).** Start from the available window, including a narrow multitasking window. Where the task benefits from parallel context, use a sidebar or tab bar for top-level destinations and a split view for list and detail. Collapse columns into a navigable sequence when they no longer fit. Resize with a selection and an active draft. Check the narrow view opens on the intended item, Back returns to the correct list, and expansion restores the appropriate columns.
- **Anchors and window controls (DIALOG-01, SCREEN-02).** Anchor contextual pickers or previews to their initiating control in a spacious window. Check the system's compact presentation when space changes, including a possible popover-to-sheet adaptation. Keep title, toolbar, and primary controls clear of window controls. Shrink the window with a presentation open. Check that the anchor or adapted presentation stays understandable and the exit remains reachable. Where supported, open the same workflow in two windows and check each window's item and draft.
- **Touch, pointer, and keyboard (HOVER-01, MENU-01, SCREEN-12, UX-09).** Check the same action by touch and with a trackpad or mouse. Where appropriate, check the system context menu, pointer feedback, and a hardware keyboard shortcut. In a multi-pane view, use Tab to move between focus groups and arrows within supported collections. Enable Full Keyboard Access for the task-level keyboard check. Verify the selection and focus when moving between panes, opening a menu, and returning to content.

## macOS

- **Menus and shortcuts (MENU-01, SCREEN-05, UX-07).** Expose applicable commands in the menu bar using familiar groups such as File, Edit, View, and Window. Use the toolbar for frequent actions on the active window or document. Preserve standard shortcut meanings when applicable, such as Command–W for closing a window. From two windows with different selections, compare the menu labels, enabled state, and scope with toolbar and shortcut behavior.
- **Window geometry and restoration (SCREEN-02, SPLIT-01, UX-04).** Verify the smallest supported window, intermediate widths that trigger overflow or pane changes, and full screen where supported. Use the title and visible selection to identify the current work. Check that frequently used commands hidden by shrinkage remain in an applicable menu or toolbar overflow. Where restoration is supported, reopen a window at a smaller size. Check that its position, pane widths, and working context remain usable.
- **Document and window scope (DIALOG-01, SAVE-01, SCREEN-12).** Use a window-attached sheet for a modal choice that belongs to one window. Place app settings at the app level. Check which window a sheet affects, what remains usable in other windows, and where keyboard focus returns after dismissal. If closing an edited document requires a choice, verify that canceling keeps the document and its changes.

## Android foundations

- **Material 3 button emphasis (SCREEN-05, BUTTON-01).** Use a filled button for high emphasis. Consider tonal or outlined buttons for secondary actions and text buttons for low emphasis. In a repeated list, check whether outlining every action obscures the content. Keep focus, pressed and disabled states legible when reducing emphasis.

- **System Back and app Up (UX-04, DIALOG-01).** Check Back against the actual history and Up against the app hierarchy. Deep-link entry can make their destinations differ. Test Back with the software keyboard or a transient layer open, from nested content, and from a root or deep-link entry. Where predictive Back is supported, start, cancel, and complete it. Confirm that the preview matches the completed destination and cancellation preserves the current state. Sample gesture and three-button system navigation where supported.
- **Insets and input method (SCREEN-02, SCREEN-12, UX-10).** For edge-to-edge layouts, allow decorative backgrounds under system bars while keeping critical content, controls, and interactions clear of bars, cutouts, and gesture areas. Check the focused field, the last scroll item, and the primary action with the software keyboard open. Repeat with gesture and three-button navigation where supported. Test side-edge gestures on a draggable or swipeable control near the system Back region.
- **Material roles, targets, and scaling (TOUCH-01, SCREEN-03, SCREEN-04, UX-09).** On touch surfaces check at least 48 × 48 dp of interactive area, including small icons. Keep visual and touch bounds distinct in measurements. Use Material 3 component and semantic roles for selected, pressed, and disabled states. Check light and dark appearances and dynamic colors if the app supports them. Test font and display size changes, including 200% font size where supported. Use TalkBack to check the destination, focused control, and task outcome.
- **Permission and content handoffs (ONBOARD-01, UPLOAD-01, SHARE-01).** Use the system permission dialog, file or photo picker, and Sharesheet where appropriate. Check cancellation, denial, and limited media access where supported. Verify return to the correct task with the expected attachment or share scope.

## Android window layouts

Use actual app window width in dp and account for height, posture, and obstructions. The Android width classes are compact below 600 dp, medium from 600 to below 840 dp, expanded from 840 to below 1200 dp, large from 1200 to below 1600 dp, and extra-large at 1600 dp and above. Use the breakpoints relevant to the app's supported layout. A window on the same device can move between classes.

| Window | Checks |
|---|---|
| Compact | Use a single main pane if side-by-side content would crowd it. For frequently switched primary destinations, consider a Material 3 navigation bar. Check selected destination, access to secondary actions, and usable space with the keyboard open. Apply NAV-02, SCREEN-02, and SCREEN-12. |
| Medium | Consider a navigation rail when it gives persistent destinations adequate room. Check whether the list and detail can fit together. A short landscape window may still need one pane. Test both sides of the app's actual navigation transition. Verify the same destination and active detail after resizing. Apply NAV-02, SCREEN-02, and UX-04. |
| Expanded, large, and extra-large | Use extra space for a purpose. Consider a list-detail layout, a supporting pane, or a feed with suitable columns. Choose a rail or drawer based on the destination structure and available space. Keep large reading areas at a usable line length. Check that an obstructing fold or hinge leaves the relevant content and controls usable. Resize or fold with a populated selection and an edited draft. Apply SCREEN-02, SCREEN-03, and UX-04. |

## Android desktop windows

- **Window controls and size changes (SCREEN-02, UX-04).** Keep content, commands, and drag regions clear of system caption controls. Test freeform resize and maximize or restore where available. Include a short window, one at minimum supported width, and any transition between navigation treatments. Where multiple windows are supported, check the selected item, app title, and draft in each window. For an Android app on ChromeOS, use the app window as the surface under review.
- **Pointer, shortcuts, and focus (HOVER-01, MENU-01, SCREEN-12, UX-09).** Check hover and relevant pointer shapes, scroll-wheel or trackpad input, secondary click for context actions, and focus order between panes. Test applicable editing shortcuts and repeat core actions with a keyboard alone. Verify that an input change or a move to another window preserves work and identifies the current focus when the user returns.

## Web and hybrid surfaces

- **Browser controls and history (UX-04, NAV-02).** Check browser Back and Forward, direct URLs, reload, and applicable link behavior. Use viewport width and browser zoom to test reflow. A web app can use platform-inspired components while retaining ordinary browser navigation, link semantics, and keyboard behavior.
- **Per-surface measurements and handoffs (SCREEN-02, SCREEN-12, TOUCH-01).** Record web viewport geometry in CSS pixels and native margins or hit areas in points or dp. Use [Measurements](measurements.md) for the available surface. In a hybrid task, check the transition between native and web content, including focus, Back behavior, and the return from a system picker or dialog where applicable.

## Record the evidence

For each platform behavior checked, record the window size, platform or browser version, relevant input or setting, transition, and outcome. Cross a layout boundary with a populated selection, active draft, or visible keyboard when the task makes that combination consequential. Use a live authorized app, simulator, emulator, or browser to verify interactions. A static capture can verify visible presentation. Mark unavailable behavior and settings as unverified.
