# V784 raw SRT highlighting verification

Date: November 29, 2026

## Focused behavior tests

Command:

```text
python -B -m unittest tests/test_v784_raw_srt_highlighting.py -v
```

Result: **PASS — 4 tests**

- Preserves leading raw comments and parses complete timed cues.
- Keeps each cue's number, timestamp, and content in one page/column location.
- Wraps long content inside the cue's existing column.
- Advances the ANSI karaoke boundary from left to right with playback time.

## Source verification

- AST parse and Python compilation: **PASS** for the active runnable, V784
  release runnable, and focused test.
- Release `--version`: **PASS** — `PAFPlayer V784 build
  2026-11-29-v784-raw-srt-highlighting`.
- Active/release byte parity: **PASS**.
- SHA-256:
  `442C36FD228011CC4CA7A2D9D170D90AD4D9C945814544DF3C8CD7BFA2EFA126`.

No audio decoder was started by these focused tests.
