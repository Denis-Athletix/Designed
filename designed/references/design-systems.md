# Design Systems

Use these rules when a finding involves shared tokens, reusable component variants, or behavior across different component containers. Start with the rendered interface. Inspect system definitions when available and distinguish observed results from implementation assumptions.

## Tokens and themes

### SYSTEM-01 — Semantic tokens and independent themes

- **When** — Multiple components or themes share visual roles such as surfaces, text, actions, or status.
- **Avoid** — Repeating raw palette values across components or using the same token for unrelated roles just because the current values match. Avoid making a change for one theme alter another unintentionally.
- **Do** — Map primitive values to semantic roles such as primary action, muted text, and destructive foreground. Map those roles to theme-specific values so each theme can change independently without changing the component API. Add a component-level token when its role needs independent control. Apply COLOR-01 to brand and status roles and SCREEN-04 to rendered contrast.
- **Verify** — Trace one shared role from its theme value to several components. Compare the same components and states in each theme. In a local preview, change one theme's value and check that its expected instances update while the other themes and unrelated roles retain their values.

## Component families

### SYSTEM-02 — Coverage across component variants

- **When** — A reusable component ships multiple sizes, styles, or content configurations.
- **Avoid** — Designing polished defaults and leaving supported combinations with missing states, inaccessible controls, or broken layout.
- **Do** — List supported variant, size, content, and state combinations. Carry the same behavior and meaning across equivalent variants. Allow deliberate differences when the role requires them. Use representative short and long content, optional slots, and missing media where supported. Check default, focus, pressed, selected, disabled, pending, and error states as applicable.
- **Verify** — Compare equivalent variants side by side with the same content and states. Exercise representative combinations where dimensions interact, such as a compact size with a long label and a busy state. Check the accessible name, hit area, and action in actual usage.

### SYSTEM-03 — Adapt to the space allocated to a component

- **When** — A reusable component appears in containers of different sizes, including adjacent containers in the same window.
- **Avoid** — A layout that only responds to the window width and clips content in a narrow pane or wastes space in a wide one.
- **Do** — Base the component's layout changes on available container space and content needs. Reflow content in task order, preserve readable labels and reachable actions, and keep selection and input when the layout changes. Apply SCREEN-02 to the surrounding screen and UX-04 to retained task context.
- **Verify** — Render the component in a narrow pane and a wide main area at the same window width. Resize the container across its reflow point. Check long labels and enlarged text. Check that focus, input, and selection remain usable during the change.
