# Design Systems

Use these rules when a finding involves shared tokens, reusable component variants, or behavior across different component containers. Start with the rendered interface. Inspect system definitions when available and distinguish observed results from implementation assumptions.

## Tokens and themes

### SYSTEM-01 — Semantic tokens and independent themes

- **When** — Multiple components or themes share visual roles such as surfaces, text, actions, or status.
- **Avoid** — Repeating raw palette values across components or using the same token for unrelated roles just because the current values match. Avoid making a change for one theme alter another unintentionally.
- **Do** — Map primitive values to semantic roles such as primary action, muted text, and destructive foreground. Map those roles to theme-specific values so each theme can change independently without changing the component API. Add a component-level token when its role needs independent control. Apply COLOR-01 to brand and status roles and SCREEN-04 to rendered contrast.
  - **Color inventory** — Sample current token definitions and rendered colors across representative views, themes, and states. Record where each color appears and the role it serves. Review near-identical values for the same role and accidental raw values. Consolidate supported duplicates through a shared primitive or role token as appropriate. Keep meaningful state, data, and theme differences.
  - **Contrast pairs** — Record the foreground role, background role, actual use, and contrast target for each supported theme and relevant state. Include normal and secondary text, feedback, and focus indicators as applicable. Verify the rendered surfaces, including hover and selection, to account for opacity, overlays, or a changed token mapping.
- **Verify** — Confirm any merged aliases preserve their intended roles in each theme and state. Trace one shared role from its theme value to several components. Compare the same components and states in each theme. In a local preview, change one theme's value and check that its expected instances update while the other themes and unrelated roles retain their values.

## Component families

### SYSTEM-02 — Coverage across component variants

- **When** — A reusable component ships multiple sizes, styles, or content configurations.
- **Avoid** — Designing polished defaults and leaving supported combinations with missing states, inaccessible controls, or broken layout.
- **Do** — List supported variant, size, content, and state combinations. Carry the same behavior and meaning across equivalent variants. Allow deliberate differences when the role requires them. Use representative short and long content, optional slots, and missing media where supported. Check default, focus, pressed, selected, disabled, pending, and error states as applicable.
  - **Shared component base** — Keep structure, keyboard handling, accessibility semantics, and shared styling in the base component. Change these through deliberate variants when the role requires it. Check that a base fix reaches every applicable variant and that intentional differences survive. Keep local edits in supported properties, slots, or override points so instances continue to inherit shared fixes.
  - **Component and variant names** — Use a readable base name and consistent property names for purpose, size, and state. An example is `Button` with `Purpose=Primary`, `Size=Compact`, and `State=Pending`. Use existing tooling conventions and record aliases where design and implementation use different terms.
  - **Design and code parity** — Map design properties to implementation properties by meaning. Keep emphasis, intent, size, and state independent when they vary separately. Document supported combinations and useful defaults. Use the same names where practical and record deliberate differences by mapping each design value to its code equivalent.
  - **Component properties** — Expose editable content, optional icon or slot visibility, and icon choice as independent properties when they can vary separately. Use a variant for a meaningful change in presentation or behavior. Use content, visibility, and instance-swap properties for independent choices instead of creating a variant for every permutation. Document defaults and valid dependencies.
  - **Stable labels and changing values** — Keep shared labels and message patterns in the component. Accept changing content as typed values, such as a count or due date. Format the complete message with locale-aware pluralization and date or number formatting. Check missing values, zero, one, many, and long values at narrow widths.
  - **Component documentation** — Show when to use the component, its supported variants and states, and the limits of its content and interaction. Include a representative example and a misuse example with an explanation of its consequence. Document applicable dimensions or size ranges, spacing tokens, slots, valid overrides, and accessibility behavior. Link those specifications to the rendered variants and supported states so implementers can check them together.
- **Verify** — Open the usage guidance and use it to choose a variant for a representative scenario. Find the same component variant in design assets and the implementation or component library when both are available. Confirm that changing emphasis preserves intent, changing size preserves behavior, and the published examples match the implementation or approved design. Compare equivalent variants side by side with the same content and states. Exercise representative combinations where dimensions interact, such as a compact size with a long label and a busy state. Swap the text, icon, and optional media in the same instance. Compare short, long, and omitted content. Check layout, action, accessible name, and retained state. Confirm that the accessible name updates when the content changes the label. Apply a shared update in a safe copy and check that instances inherit it and retain their supported local overrides.

### SYSTEM-03 — Adapt to the space allocated to a component

- **When** — A reusable component appears in containers of different sizes, including adjacent containers in the same window.
- **Avoid** — A layout that only responds to the window width and clips content in a narrow pane or wastes space in a wide one.
- **Do** — Base the component's layout changes on available container space and content needs. Reflow content in task order, preserve readable labels and reachable actions, and keep selection and input when the layout changes. Apply SCREEN-02 to the surrounding screen and UX-04 to retained task context.
  - **Sizing by role** — Reserve fixed dimensions for parts that need stable geometry, such as an icon slot. Size labels and content groups to their contents where space allows. Let flexible regions fill the available space, then wrap or grow around content where needed. Keep only constraints that the design needs and test whether they hide long labels or actions.
  - **Actions anchored to media** — For controls like Save over an image, anchor consistent insets to the image frame. Preserve the safe region and separation from adjacent controls as width, aspect ratio, or direction changes.
  - **Responsive documentation and parity** — Document the content, layout, and action changes at each meaningful transition. Record the actual container or viewport thresholds used in implementation and compare them with the approved design. Let the same component adapt when the behavior is shared. Use separate variants for changes that require a different presentation or interaction.
- **Verify** — Render the component in a narrow pane and a wide main area at the same window width. Resize the container across its reflow point. Check long labels and enlarged text. Compare media-relative insets and action reachability on both sides of a layout change. Check that focus, input, and selection remain usable during the change. Compare the documented and rendered layouts just below and above each applicable threshold, and record intentional differences.

## Design handoff

### SYSTEM-04 — Identify the implementation-ready design

- **When** — An audit includes shared design assets, prototype files, or annotations used to guide implementation.
- **Avoid** — Giving current screens and draft explorations the same status or leaving a developer to infer which variant, transition, or state is approved.
- **Do** — Give approved screens a clear status and make them easy to locate by feature. Link the component variants, relevant states, behavior notes, and prototypes that explain their implementation. For interactions, specify the trigger, resulting state, timing where it affects use, and behavior on interruption, failure, and return. Give the prototype an entry point and describe any behavior it leaves to the implementation. Label experiments and superseded versions separately. Keep examples and annotations current when the approved design changes. Use the team’s existing file structure if recipients can identify the intended materials.
- **Verify** — From the handoff entry, find the approved screen, its component variants, and the behavior for a representative interaction and failure. Compare their status and version. Follow a representative interaction in the prototype and compare its documented fallback and outcome. Check that a nearby experiment or archived example is distinguishable from the approved design.
