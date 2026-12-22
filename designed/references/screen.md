# Whole-screen rules

Review the screen in the context of the user's main task and the product's existing identity. Use the rules that match observed problems. Record affected viewports and states so each proposal can be checked after implementation.

Use available inspection tools to verify suspected issues. Inspect rendered spacing, interactive bounds, wrapping and overflow. Measure contrast against the rendered background as described in SCREEN-04. Record the viewport, state, measurement, unit, and comparison that support each finding. Distinguish CSS pixels from image pixels. If evidence is limited to a screenshot, describe visible issues and flag checks that require the live interface.

### SCREEN-01 — Hierarchy and composition

- **When** — Users need to identify the screen, understand the main information, or choose a next step.
- **Avoid** — Equal emphasis on competing actions, secondary destinations that divert users from their current task, and primary content pushed out of view by low-priority material. Avoid detaching feedback from the action it describes or forcing symmetry that separates related actions or changes their apparent priority.
- **Do** — Put the task-defining label, key information, and primary action in a clear reading order. Group related information and position local actions and feedback near their target. Put the differentiating words early in headings and list labels so readers can scan similar items. Use size, weight, and spacing to establish a few clear levels before adding accent colors.
  - **First viewport and page sections** — Make the concrete benefit or immediate task outcome apparent on entry. A landing page can show what the offer lets people accomplish. A returning user can get that context from the active work, such as the next records to review and the action that resolves them. Keep the primary path evident and give legitimate alternatives and exits their own findable place. Keep centering and additional actions where they support the reading order and distinct user intents. Repeat section layouts for equivalent content. Let sections with different tasks, such as demonstrating a result and choosing a plan, emphasize what each task needs.
- **Verify** — Enter the screen through its normal route. Check the first viewport and the full screen. Identify what draws attention first, the benefit or immediate outcome it communicates, and which object each action affects. Check the returning flow where applicable and confirm users can start their work directly. On a landing page, check whether the offer, each action's purpose, and the role of each section stay clear. Check that a wrapped action still reads as part of its group. For example, if a fourth export link appears to belong to the help text below, test a two-column arrangement at intermediate widths. Keep natural wrapping when the relationship stays clear. Check that secondary destinations neither obscure the primary action nor hide legitimate alternatives or exits.

### SCREEN-02 — Spacing, alignment, and responsive layout

- **When** — A screen groups related elements, aligns repeated content, or adapts to changing space.
- **Avoid** — Crowded lists where adjacent rows are hard to scan or tap separately. Avoid switching alignment between equivalent row labels, using diffuse shadows that blur group boundaries, and fixing widths that clip content or hide actions.
- **Do** — Use a consistent rhythm for equivalent gaps and padding, following existing spacing tokens. Keep related items close and use larger gaps between groups. Fit density to the task. A comparison table can use compact rows, while a reading or decision view benefits from more space between groups. Preserve readable text and usable targets in dense layouts. Keep headings with their content, captions with their figures, and paired labels and values within a scannable span. Align equivalent content to shared edges. Add a divider where it helps users track dense rows or recognize a meaningful section boundary. At narrow widths, stack groups in task order and move secondary tools to a discoverable control when needed. For content that depends on a two-dimensional layout, such as a comparison table, apply UX-10 to any independent scroll region. Use UX-11 and UX-13 to check whether constrained regions have enough usable space.
  - **Split layout** — Consider side-by-side panes when users benefit from seeing related content together, such as a list and its selected detail. Use available space and the minimum usable dimensions of both panes, including in near-square windows. Fall back to a single-pane sequence when either pane would be hard to use. Preserve task state through the change using UX-04.
  - **Mixed-size grids** — Size tiles by the content and its relative importance. Preserve a coherent reading order and make equivalent items easy to compare after reflow.
- **Verify** — Check group boundaries, equivalent gaps, and row alignment at narrow and wide widths and just around reflow points. Check whether each divider helps users follow the grouping or track a row. Check near-square dimensions and transitions both ways when the layout switches between split and single-pane views. Use representative data, then test long names and labels, large amounts with units, and missing images where relevant. For collections, check zero and hundreds of records where supported. Check clipping, collisions, unexpected page-level horizontal scrolling, and missing controls at increased text size and browser zoom. Tap adjacent rows and verify that each opens its own item.

### SCREEN-03 — Typography and numbers

- **When** — Readers scan headings and labels or compare values across rows and cards.
- **Avoid** — Switching fonts, weights, or italics between equivalent roles without a meaningful distinction. Avoid full-width prose in wide layouts, tight line spacing, and justified text that creates distracting word gaps. Avoid separating values from their units or mixing precision for comparable figures.
- **Do** — Use the existing type roles for headings, labels, body text, and values. Consolidate styles that serve the same purpose. Limit the width of sustained prose independently of the page grid. For English prose, start with left alignment, approximately 45–75 characters per line where space allows, and enough line spacing to follow wrapped lines. Let narrow screens wrap naturally. Break longer passages with descriptive headings where the topic changes. Keep values and units readable together. Use locale-appropriate formatting and consistent precision for comparable figures. Consider tabular numerals and aligned values and headers for numeric columns.
  - **Type scale** — Map the rendered sizes and weights to their roles. If several sizes differ by a pixel yet look interchangeable, consolidate them. When no scale exists, try four or five steps. A 1.25 ratio from a 16 px web reading size gives approximately 16, 20, 25, 31 and 39 px. Use only the steps the content needs. Keep smaller captions distinct from sustained prose.
  - **Weight and leading** — Try regular body text and semibold headings. Start with line heights near 1.5 for paragraphs and 1.2 for large headings. Adjust for the typeface and actual wrapping. Preserve a working product scale when the hierarchy is clear.
  - **Heading wraps** — When a short word sits alone on the final line of a heading, try a balanced wrap if the words fit within the available width. Preserve meaningful phrase breaks and intentional display typography. Allow natural wrapping in tight space, at enlarged text sizes, or when rebalancing would cause overflow or obscure meaning.
- **Verify** — Compare a two-line heading, paragraph and caption together at normal and enlarged sizes. Check that each role is recognizable, heading lines stay grouped and tall glyphs remain clear. Inspect headings with the rendered font at the affected widths, including near wrap points and with varied content. Check that a different break genuinely fits before flagging a lone short word. Test long labels and large or negative values. Confirm that units, signs, and decimal places remain clear. Verify that a slow or unavailable font does not obscure or overlap essential text.

### SCREEN-04 — Color, contrast, and state

- **When** — Text must remain readable or users need to distinguish interactive and status states.
- **Avoid** — Low-contrast text over a changing background, success and error cues conveyed only by hue, and focus rings that blend into adjacent surfaces.
- **Do** — Use existing semantic color tokens. Pair meaningful color differences with text, shape, or another visible indicator. Give focus, selection, disabled, and error states distinct treatments where they apply.
- **Verify** — Measure the rendered foreground against its actual adjacent background in supported themes and relevant states. For gradients, images, or translucency, check the lowest-contrast region that can appear behind the content. Include small secondary labels and meaningful icons. For WCAG AA web targets, check at least 4.5:1 for normal text and 3:1 for large text and applicable non-text cues. Check that states remain understandable without relying on color.

### SCREEN-05 — Icons and controls

- **When** — Users need to tell which elements are actionable and what each action will do.
- **Avoid** — Unlabeled unfamiliar icons, one control performing unrelated actions, and adjacent targets that are easy to activate by mistake. Avoid repeated decorative icons that make headings, states, or actions harder to pick out.
- **Do** — Reuse familiar control shapes and icon meanings. Label unfamiliar or consequential actions and give icon-only controls accessible names. Separate distinct actions and leave enough space for touch. Expose control states such as selected or expanded.
- **Verify** — Check that icons help readers find or distinguish their associated content, controls, or states. Check the action names, rendered hit areas and gaps between adjacent targets. Test activation with pointer, touch where supported, and keyboard. Confirm the controls expose their states.

### SCREEN-06 — Interface copy

- **When** — Text explains a product offer, names a task, guides a decision, or explains an outcome.
- **Avoid** — Vague promises that leave the offer unclear, generic action labels such as “Continue” when the next step is unclear, inconsistent terms for the same object, and errors with no next step.
- **Do** — Describe the capability or result in terms that matter to the intended audience. Name the action and its object when needed, such as “Send invitation.” Use the product's terms consistently and keep material conditions beside the decision they affect. Write errors that identify the problem and an available way to recover.
- **Verify** — Check whether the offer and intended result are clear from the copy in context. Follow the action and compare the result with its label. Check that short and long states, including empty and error states, give enough context to proceed.

### SCREEN-07 — Product imagery and signature details

- **When** — Imagery, a product example, or a distinctive cue helps people recognize the product, judge a capability, interpret a state, or follow an object across views.
- **Avoid** — Generic decoration that crowds out the task, examples that misrepresent available capabilities or measured results, and crops that hide the subject. Avoid stripping out a useful cue for uniformity or repeating it on unrelated controls.
- **Do** — Identify the cue and the job it performs. For example, a playhead can connect a selected frame to its position on a timeline. Keep that relationship when refining the surrounding controls. Use truthful product examples and existing brand assets where relevant. Label illustrations and sample data when someone could mistake them for actual product states or results. Provide text alternatives for meaningful images. If a cue impairs accessibility, preserve its meaning through a clearer treatment.
- **Verify** — Check the cue at each target size and in different states. Confirm its meaning remains clear without relying on color or motion alone. Identify which cues convey the product's purpose even without its logo. Compare examples and claims with product evidence when available. Check whether the presentation makes illustrative or sample material clear. For imagery, check crops, adjacent text and the experience when an asset fails to load.

### SCREEN-08 — Motion and continuity

- **When** — A change replaces content in the same view, opens a deeper view, transforms the same object, or gives immediate feedback on an interaction.
- **Avoid** — Moving unrelated parts of the screen, obscuring where the user came from, delaying controls, or conveying a change through movement alone. Avoid concurrent loops and scroll effects that distract from the task.
- **Do** — Match the transition to the relationship between the two states.
  - **Contextual** — Keep the surrounding structure in place while updating its content. When users switch tabs or apply a filter, keep navigation and controls stable and update the selected tab or filter and its results. If a list or grid reflows after filtering, use brief motion when it helps users track surviving items. Let users read and act on the updated results as soon as they are ready.
  - **Drill-down** — Preserve the relationship between a parent view and its detail. When a list opens a record, show the record's identity and a clear way back. Restore relevant list context on return, such as filters, scroll position, or focus.
  - **Continuous** — Keep the same object identifiable as its presentation changes. A thumbnail can expand into its photo viewer, or a mini player into the full player. On return, reconnect it to the originating control when available.
  - **Anchored** — When a menu, popover, or other surface originates from a visible control, use placement or motion that makes that origin apparent. Render essential text and controls as soon as they are usable. Keep any entrance animation on optional elements from blocking the task. Start dismissal immediately. Use a shorter exit or close without animation when reversing the entrance would delay focus restoration or the next action.
  - **Frequent interactions** — Keep feedback brief and local for repeated actions such as toggling a switch or opening and closing an accordion. Update the visible state as soon as it is ready. Let users interrupt the motion or continue with the next action while it runs. Apply BUTTON-01 to button feedback.
- **Verify** — For contextual changes, check that controls stay stable and results match the selection. Filter a list or grid and check that surviving items remain easy to track. For drill-down, check the item identity and return context. For continuous changes, check that the same object and relevant state persist both ways. Dismiss a temporary surface and immediately use the next control. Open and close an accordion at task speed and reverse a change mid-transition. Check that motion does not queue and that the interface continues from the visible state with focus and actions intact. Scroll quickly past any entrances, and check that content remains visible and usable. In reduced motion, use a simpler transition or immediate update and verify the same state and feedback.

### SCREEN-09 — Predictable input and editable defaults

- **When** — The interface can interpret predictable input variations or suggest a value from reliable context.
- **Avoid** — Defaults that silently override a user's input or commit a consequential choice on their behalf.
- **Do** — Accept predictable input variations and suggest an editable value when the product has reliable context. For address entry, populate fields from a chosen suggestion and let users edit individual fields, including apartment or unit details. Keep manual entry available if the offered addresses are incomplete, inaccurate or unavailable. Where useful, offer to reuse the shipping address for billing. Show meaningful assumptions where they affect the result. Keep users able to review consequential choices and correct or override suggestions. Apply UX-03 to redundant steps in the task.
- **Verify** — Try equivalent input formats, missing context, and an incorrect suggestion. Check that accepted formats produce the intended value. Select an address suggestion, edit a populated field and add a missing unit. Enter an address manually with no matching suggestion and confirm that the reviewed address reflects the final entries. Confirm users can recognize, change, or decline the suggestion before it affects a consequential action.

### SCREEN-10 — Optical alignment of icons, text, and controls

- **When** — Icons, labels, or buttons appear at the same visual level, such as in a navigation bar, toolbar, or row of actions.
- **Avoid** — Outline strokes that look much heavier or lighter than their neighbors, mixed corner treatments within one icon family, and fill styles that imply inconsistent selection. At equal dimensions, a circle can look smaller than a square and a centered play triangle can look off-center.
- **Do** — Reuse a coherent icon family. Match perceived stroke weight and corner treatment across comparable icons. Align equivalent controls to the shared grid and adjacent text to a shared baseline where appropriate. Adjust a glyph's size or position within its slot to balance its apparent size and center. Balance the icon and visible text within the button as a group. Keep the control's hit area and alignment stable. Use filled and outlined variants intentionally, such as a filled icon for the selected tab and outlines for the other tabs.
- **Verify** — Compare adjacent icons, text, and buttons at actual rendered size. Check legibility, stroke weight, corner treatment, and perceived balance. Include text-only, icon-only, and icon-with-label variants where present, plus long labels that wrap. Switch selection and check that the control stays in place and its hit area remains the same.

### SCREEN-11 — Layout stability while content changes

- **When** — Late content, an image, a banner, or async feedback can arrive while users are reading, scrolling, or about to activate a control.
- **Avoid** — Inserting a banner or replacing a placeholder in a way that shifts an existing control under the user's pointer or finger. Avoid overlays that hide the task or obstruct focus.
- **Do** — Reserve space for content of known size, including media aspect ratios. Match placeholders to the eventual layout. Where size is unpredictable, place late feedback in a region that minimizes disruption or wait for a natural break in the interaction if the update can wait. Keep the current reading position and actionable controls stable during the update.
- **Verify** — Delay the network response or trigger the update while scrolling and while pointing at a control. Check that the same control stays under the pointer for activation. Check keyboard focus, long content, missing assets, and reduced motion.

### SCREEN-12 — Visible, unobscured keyboard focus

- **When** — Users navigate screen regions and controls with a keyboard or another sequential input device.
- **Avoid** — Suppressing focus indicators, arranging focus in an order that conflicts with the task, and scrolling a focused item behind a sticky header, footer, or overlay.
- **Do** — Use a clearly visible keyboard focus indicator with sufficient contrast against the adjacent surface. Align reading, visual, and focus order with the task as the layout reflows. Keep focused controls in view. When a temporary surface closes, restore focus to its trigger or the logical next control if the trigger is gone.
- **Verify** — Enter the page and navigate forward and backward with the keyboard. At narrow widths and increased zoom, verify visible focus through scroll regions, sticky elements, validation, and any open and close states. Check that opening and closing temporary surfaces leaves focus in a predictable location.

### SCREEN-13 — Visual consistency across components

- **When** — The same action, state or value appears in multiple regions, views or variants.
- **Avoid** — Reviewing each instance in isolation, treating unrelated roles as interchangeable or applying a global style change to correct a single exception.
- **Do** — Compare peers side by side at the same scale and state. Check control dimensions, internal spacing, label alignment, typography, icons, state cues and value formats. Use the product's established pattern as the baseline. Identify the mismatched pair and explain what users could misread. For example, align time formats in two equivalent frame lists. A compact timeline may show tenths while a precision editor shows hundredths. Retain that distinction when the tasks justify it and keep the underlying time intact.
- **Verify** — Compare the same record in both places with short and long values. Check rounding boundaries, units, locale and selected states where relevant. Confirm equivalent controls still convey the same action. After a shared change, inspect a neighboring component that should remain unchanged.
