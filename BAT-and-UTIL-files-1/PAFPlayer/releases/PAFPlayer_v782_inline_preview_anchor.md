# PAFPlayer V782

November 29, 2026

Inline playback now positions the HUD and karaoke in the rows it reserved at
the live cursor. This keeps previews below earlier output when launched from
a transcription or other batch script, even when `LINES` is stale. If a resize
changes the console geometry, the preview reserves fresh rows before it
repaints.

[Inline lyric preview documentation](../docs/README.md#inline-lyric-preview)
