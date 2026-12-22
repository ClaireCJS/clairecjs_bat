# PAFPlayer V816 — persistent historical shuffle and LRC preview

Released December 19, 2026.

`#shuffle` and `#historicalshuffle` enable history-based shuffle and save both
Shuffle and ShuffleMode immediately. The shared command reader handles playing
and paused playback. Repeating either command keeps history mode enabled.
The owner updates its saved-settings snapshot, clears CLI persistence exclusions,
and invalidates successor preparation. A session previously randomized explicitly
returns to the existing background history-rebuild path. Manual queue and repeat
settings are untouched. Save errors produce a HUD error rather than success.

`--raw-lrc-highlighting` / `--lrc` use the same raw column renderer as
`--raw-srt-highlighting` / `--srt`. LRC end times are inferred in memory from
line length and bounded by the next cue. Explicit SRT ends remain unchanged.
The preview follows the playback clock and supports seeking and live lyric reload.

Both raw-preview defaults are on in simple playback. SRT wins when both sidecars
exist; otherwise LRC is used. Explicit format flags imply simple playback and
choose one format for that run (last flag wins). Defaults never force the main
player into simple mode. Missing sidecars silently omit the panel.

`--set-raw-srt-highlighting=on|off` and `--set-raw-lrc-highlighting=on|off`
save defaults; space-separated values also work. Settings-only calls exit without
starting playback. No source lyric files are converted or overwritten.

Validation: focused shuffle dispatch/persistence, raw LRC timing, source selection,
default setter, existing SRT layout and hash-input tests; syntax and bundled-source
verification. Live audio was not interrupted for verification. Restart using the
updated sandbox player to load the new commands.
