# PAFPlayer V796 release notes

Released December 1, 2026.

## Changes

- `.mp4` is now a supported media extension everywhere the shared media gate is
  used: direct paths, playlists, folder scans, searches, drops, and instance
  handoff. FFmpeg continues to perform the actual audio decode.
- The reported `Dolby Digital AC-3 5.1.mp4` was verified as a readable container
  with a six-channel AC-3 `5.1(side)` stream; a two-second silent decode passed.
- Alt+3 in the player console opens the current file in the playlist window's
  existing tag editor. There is no second tag-editing implementation.
- Playlist windows open automatically for playlist playback by default.
  `--show-playlist-window` and `--dont-show-playlist-window` override one run;
  `--set-default-show-playlist-window=yes|no` saves the preference.
- Raw-SRT layout now prefers four columns when three and four have the same page
  count and row use. Whole cue blocks remain indivisible.
- Alt+F6 invokes the same editor path as `#esrt`. Processing-previous moved to
  Alt+Shift+F6; Alt+F7 remains processing-next.
- If no SRT exists but lyrics do, the editor opens in limited plain-text mode,
  disables timing controls, and saves an exact-stem TXT sidecar.
- Saving an SRT regenerates its exact-stem LRC through a runtime-frozen
  `srt2lrc.py`. The runtime checks Claire's GitHub copy no more than every 183
  days and validates a candidate before verified replacement.

## Verification

- Focused V796 tests: 4 passed.
- Alt+F6/editor/LRC tests: 6 passed.
- DTS/shared media-gate regression tests: 4 passed.
- Raw-SRT focused tests: 4 passed.
- V786–V789 console/raw-SRT regressions: 24 passed after their expectations were
  aligned with V793's intentional tight-arrow format.
- `py_compile` passed for the active single-file player and both changed source
  modules.
- The single-file embedded playlist-window and SRT-editor sources match their
  canonical `src` files.

## Limitation

Accepting MP4 means PAFPlayer can pass a contained audio stream to FFmpeg. It
does not turn PAFPlayer into a video renderer; the video stream is ignored.
