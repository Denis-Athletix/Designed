# Media & Playback

Apply these rules when users listen, watch, read a live transcript, or inspect an image. Use [GALLERY-01](rules.md#gallery-01--preview-and-selection-of-media) for item selection and carousel rotation. Use SCREEN-08 for motion and reduced motion.

## Playback and listening

### MEDIA-01 — Playback controls and retained position

- **When** — A view plays audio or video.
- **Avoid** — Unexpected sound, pause controls that disappear during interaction, losing position when switching presentation, or presenting a failed playback request as active.
- **Do** — Provide reachable play and pause controls. Make mute and sound state clear when audio is present. For seekable media, show the current position and duration and support precise seeking. For live media, show live status and any actual seek limits. Where fullscreen helps and is supported, make entry and exit obvious and preserve position, pause state, and sound settings. Restore focus to the player on exit. Preserve playback context through layout changes or interruptions where supported. Respect explicit playback preferences and platform restrictions on autoplay.
  - **Seek controls** — Give a thin track a usable hit area. Show the intended seek position while users scrub. Keep the elapsed time and total duration or remaining time clearly labeled. Offer keyboard seeking and a tap or button alternative to dragging where supported. Use chapters, a waveform, or a labeled replay graph when it helps users find a passage. Keep the seek control and its accessible value usable without the graphic.
  - **Current and next item** — Identify the current media independently of any animated equalizer or waveform. Show the next item when playback can advance automatically and that information helps users intervene. If playback speed is adjustable, expose the current speed and keep seeking tied to media position.
- **Verify** — Play, pause, seek, mute, and restore sound with supported input methods. Enter and exit fullscreen while playing and while paused. Check position, sound, and focus after each change. Interrupt playback and check that buffering or failure is distinct from playing. Verify recovery without unexpected audio or restarting from the beginning unless the media requires it. Test seeking near each end of a thin track, by tap, drag, and keyboard where supported. Change playback speed and confirm that the position and labels still match the media. In a queue, compare the announced and visible current and next items before and after advancing.

### MEDIA-02 — Audio preview and independent selection

- **When** — Users can audition audio before choosing an item, voice, or sound.
- **Avoid** — Treating a preview as a committed selection, triggering audio just by moving focus, or letting multiple previews compete for attention.
- **Do** — Give each preview a separate named play or stop control and show which item is audible. Keep the chosen option stable during audition. Start sound on an intentional preview action. For audition lists, stop the previous preview when another starts. Stop or suspend a competing source when simultaneous playback would interfere. Allow mixing when overlapping audio is part of the task and users control it. Handle rapid changes so the latest intentional preview owns the playback state. For an A/B audio demonstration, label both conditions and use the same source passage and starting position where possible. Keep unrelated playback settings stable when switching. Explain what the recording or simulation represents and any material limits of the comparison. Apply PRODUCT-02 when it informs a purchase.
- **Verify** — Choose one option and preview two others in quick succession with keyboard and touch where supported. Check that the choice stays selected, only the intended preview is audible, and the visible and accessible states agree. Stop playback and leave the preview surface. Check that sound stops when the preview is no longer available. For an A/B demo, switch both ways during a representative passage. Confirm the active condition, source, and position agree with the comparison labels.

### MEDIA-03 — Live transcript updates and reading position

- **When** — Speech is transcribed while audio or video is live, playing, or being recorded.
- **Avoid** — Duplicating lines when partial text becomes final, desynchronizing text from the source, or forcing readers to the newest line while they read earlier text.
- **Do** — Add transcript segments as they arrive. Update provisional text in place when a correction applies to the same segment. Identify provisional text when it can materially affect interpretation. Keep timestamps or the current line aligned to the media position where supported. Follow new text while the reader is following live or current playback. Preserve the reading anchor when they scroll away and provide a visible way to resume following. Batch live announcements at meaningful boundaries so screen readers can continue reading.
- **Verify** — Send several partial updates and a correction for the same segment. Check for duplicate text, missed finalized lines, and avoidable jumps. Scroll back during another update, then resume following. If seeking is supported, seek to an earlier passage and check the matching segment. Repeat with a screen reader.

## Images

### MEDIA-04 — Image magnification and reset

- **When** — Users need to inspect detail beyond the size of an image preview.
- **Avoid** — Requiring hover or a gesture as the only path to magnify, trapping page scroll, or cropping relevant parts with no way to reach them.
- **Do** — Keep the full image available at a fit-to-view scale. Offer named controls for zooming in, zooming out, and returning to the fit view where needed. Support touch and keyboard access to the magnified area. Add pinch or pointer-centered zoom when it helps users keep a detail in view. Bound panning so all image edges remain reachable. Preserve browser and device magnification. If an overlay provides the zoomed view, follow DIALOG-01 for dismissal and focus.
  - **Local magnification** — When a lens helps inspect one detail, show which part of the original image it magnifies and keep surrounding context visible. Match movement of the lens to the detail under inspection. Give keyboard and touch users a clear way to move the inspected area or use the full-image zoom. Keep the control for returning to the original view reachable.
- **Verify** — Open, zoom, pan to each edge, reset, and return using keyboard and touch where supported. At a narrow viewport, confirm that users can inspect details and still reach close and reset. Check that normal page scrolling or magnification remains available outside the intended image interaction. If a lens is available, inspect near each edge, move to another detail with the supported inputs, and confirm the magnified region matches the original.
