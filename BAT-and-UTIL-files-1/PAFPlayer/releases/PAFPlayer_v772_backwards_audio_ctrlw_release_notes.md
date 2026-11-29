# PAFPlayer V772 — actual reverse audio and safe Ctrl+W

## What changed

- Backwards mode no longer feeds the original memory-buffered stream to FFplay. It decodes from the prepared reversed audio cache, so the audible samples run backward as the source-time playhead decreases.
- Karaoke continues to select timed lyric cues from that decreasing source-time playhead, keeping lyrics aligned with reverse playback.
- Ctrl+W no longer maps to STOP. Ctrl+C, Ctrl+Break, and Alt+F4 remain stop controls; Ctrl+Q/Alt+Q/Ctrl+Alt+Q remain quit controls.

## Validation

Static Python syntax and active/versioned runnable parity were checked. A live audio playback session was not available for verification.
