# PAFPlayer V787

November 29, 2026

Raw subtitle previews reserve at most 12 rows above the compact inline HUD.
The panel shrinks to its content, packs whole cues across columns, and preserves
the calling script's output above playback.

Cue headings use this format

`🕒 1: 00:00:01,000 → 00:00:03,000:`

The cue number shares the timestamp line. Start timestamps are green, end
timestamps are orange, and lyric lines retain the microphone marker. Empty
timed cues keep their heading.

Verified with simulated playback on a 380-column, 120-row terminal. The compact
reservation uses multiple columns and emits no full-screen erase or cursor-home
sequence. Existing command, quit, and inline-preview checks also pass.

[Raw SRT preview documentation](../docs/README.md#raw-srt-highlighting)
