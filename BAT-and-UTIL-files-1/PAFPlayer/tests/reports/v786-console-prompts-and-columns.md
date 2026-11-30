# V786 console verification

November 29, 2026

29 focused tests passed.

- Command entry preserves normal timeout behavior and supports a persistent
  restore chooser with grey prefix completion, Tab, Enter, and Escape.
- Raw SRT columns retain whole cues, fit clock and microphone markers, cap width
  at 48 cells, distinguish start and end colors, and repaint completed cues.
- Mocked playback exercises the real Q menu through its half-second pulse and
  quit. The final Done line erases the remaining screen with ESC[J.
- Height aliases and palette restoration run through the playing and paused
  playback loops. Palette restoration preserves tallest-height selection.
- Existing interrupt handling and simple-mode splash checks passed.
- Existing Alt+F6/SRT-editor/LRC integration passed after synchronizing the
  embedded editor with the editable source.

Compiled the active runnable and all 40 embedded modules. Each embedded module
matches its editable source. The release runnable exactly matches the active
runnable.

Playback tests use a simulated decoder. Audio hardware and the user's running
playback session were not used for these checks.

Release SHA-256

bd68262c1d90ab503db86a54b603e47b8f4399a8d22cadd2858a297c1ed818e7
