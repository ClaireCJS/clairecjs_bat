# PAFPlayer V784 — raw SRT highlighting

Released November 29, 2026.

## Added

- `--raw-srt-highlighting` implies the lightweight `--simple` presentation and
  prints the selected raw SRT in columns above the compact playback HUD.
- Leading comments and complete cues are preserved. A cue's number, timestamp,
  and every content line are packed as one indivisible block, so another column
  cannot begin with an orphaned lyric fragment.
- Long content wraps inside its cue's column. Oversized subtitle collections
  page only between whole cues.
- The current cue fills left to right with a fractional-character color fade.
  It consumes PAFPlayer's canonical millisecond playback timestamp rather than
  maintaining an independent timer.
- An explicit `--use_srt FILE` is supported. LRC and plain-text overrides are
  rejected because this mode intentionally displays raw SRT structure.

## Safety and compatibility

- The normal SRT parser, karaoke selection, seeking, pause/resume behavior, and
  audio renderer are unchanged.
- The extra panel exists only in the inline console reservation. Without the
  option, `--simple` retains its prior geometry.
- If a single cue cannot fit intact, PAFPlayer reports the geometry problem and
  continues playback without drawing over the compact player.
