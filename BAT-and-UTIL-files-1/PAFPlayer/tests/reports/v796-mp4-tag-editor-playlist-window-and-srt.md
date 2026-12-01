# V796 focused verification

Date: December 1, 2026

## Results

- `test_v796_mp4_tag_editor_playlist_window.py`: 4/4 passed.
- `test_v785_alt_f6_lyrics_editor_lrc_sync.py`: 6/6 passed.
- `test_v792_dts_hd_input.py`: 4/4 passed.
- `test_v784_raw_srt_highlighting.py`: 4/4 passed.
- `test_v786_console_prompts.py` through `test_v789_compact_timestamps_and_preview_exit.py`:
  24/24 passed. These overlap because later modules import the shared V786 harness.
- Syntax/source verification: passed.
- Actual reported MP4: FFprobe found AC-3, 6 channels, `5.1(side)`; FFmpeg decoded
  the first two seconds to the null muxer with exit code 0.

## Scope

No enormous full-suite audit was run. Testing stayed focused on the changed
media gate, SRT layout/editor behavior, key routing, playlist-window integration,
and source/bundle parity.
