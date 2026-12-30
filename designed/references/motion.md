# Motion Design

Start with [SCREEN-08](screen.md#screen-08--motion-and-continuity). Name the relationship or state change motion helps users follow. Establish a usable static state and preserve its information, controls, and outcome with reduced motion. Choose movement, timing, and easing for the actual distance, input, and task. Check the first frame, settled state, and a reversal where the interaction supports one. Check legibility and focus throughout any moving overlay or changing background with SCREEN-04 and SCREEN-12. Apply [Platform Detection](platforms.md#platform-detection) before changing a standard transition or system gesture.

### MOTION-01 — Scroll-driven motion without scroll traps

- **When** — Progress through a page drives a reveal, pinned sequence, or decorative effect.
- **Avoid** — Capturing wheel or touch input to force a sequence, keeping essential content hidden after a fast scroll or anchor jump, and pinning a scene over focused controls or the next section.
- **Do** — Keep the normal scroll path and place content and controls in their logical reading order. When scroll progress conveys a relationship, let it follow the actual position in both directions. Bound any pinned segment and preserve a readable layout when the available height is short. Show essential content on direct entry and on keyboard focus. Provide a static sequence with equivalent content for reduced motion or when the effect is unavailable.
- **Verify** — Enter before, inside, and after the segment, including a direct anchor where supported. Scroll slowly and rapidly in both directions. Tab through the content and check that focus remains visible. On touch and in a short viewport, confirm that normal scrolling reaches the next section. Repeat with reduced motion and compare content, order, and available actions.

### MOTION-02 — Morphing navigation with stable controls

- **When** — A header, navigation bar, or menu trigger changes its size or shape while serving the same navigation task.
- **Avoid** — Moving or replacing a focused trigger during activation, showing an icon that describes the wrong panel state, or relying on the morph to reveal destinations.
- **Do** — Preserve a named, operable trigger and stable hit area through the change. If the trigger alternates between menu and close, synchronize its visible cue and exposed expanded state with the actual panel. Keep the current destination recognizable in each layout. Preserve the scroll anchor as a header changes size using NAV-01. Keep menu interaction and dismissal aligned with GROUP-01. With reduced motion, show the intended end state directly or use a brief, simple change.
- **Verify** — Open and close with supported input methods. Reverse an in-progress change and compare the visible cue, exposed state, and reachable links with the panel. Scroll across a compacting header threshold in both directions. Repeat while the trigger has focus and with reduced motion. Check that dismissal restores usable focus.

### MOTION-03 — Shared elements across views

- **When** — The same record, image, or player opens from a summary into another presentation, and a recognizable element can carry its identity.
- **Avoid** — Animating a different record as if it were the same one, exposing duplicate interactive targets, or waiting for a missing origin before showing the destination.
- **Do** — Keep an identifying title, image, or selection cue recognizable in both views. When the origin is visible, a brief shared-element transition can connect the two presentations. Preserve the item's reading or playback state. Let the latest action settle correctly if users reverse direction. Where the origin is offscreen, removed, or unavailable on direct entry, use a simple update and restore the nearest useful context on return. Apply UX-04 to focus and position. Preserve the identity cues and return behavior with reduced motion.
- **Verify** — Open a visible item, reverse midway, and return after the source has scrolled away or changed order. Use a deep link where supported. Check identity, keyboard focus, and reading or playback position in each case. Compare the static and animated paths for equivalent content and actions.

### MOTION-04 — Stacked cards and carousel choreography

- **When** — Cards overlap to suggest depth or move together when users advance through a collection.
- **Avoid** — A stack that hides information needed to choose, competing movement across cards, or indicators that settle on a different item from the one shown.
- **Do** — Keep the active card readable. Reveal only enough of neighboring cards to convey order or more content, and make any actionable neighbor unmistakable. Provide a stable way to browse the full sequence. When movement explains a change in order, coordinate the outgoing and incoming cards around one direction and final selection. Keep controls and focus stable. Make decorative clones inert and keep fully hidden slides out of the focus order. Use GALLERY-01 for labels, selection, navigation, and rotation. With reduced motion, keep the same selection and available controls in a static presentation.
- **Verify** — Move forward and back, reverse quickly, and cancel a gesture where supported. At narrow and wide sizes, check the settled item against the visible and exposed selection. Confirm that hidden cards do not take focus and visible actions remain reachable. Repeat with reduced motion and use the controls to reach the last card without a swipe.
