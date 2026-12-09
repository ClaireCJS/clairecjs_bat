# PAFPlayer V803 — Artwork font coverage runtime

December 7, 2026

Add fonttools==4.51.0 to the pinned core dependencies, private-runtime import
verification and required readiness checks. The current private runtime now
contains this package and its wheel under runtime/downloads/fonttools.
Existing Pillow font fallback can therefore detect that Segoe UI Emoji lacks
U+1F80A and select Segoe UI Symbol. Restart running players to clear previously
cached empty font coverage.

Verification used the actual private Python runtime and Windows fonts: all four
Emojimaxx direction arrows select seguisym.ttf and have glyph coverage; ordinary
text retains Arial. Main source/runtime builder syntax and all 42 embedded
module compilation/source parity checks passed. No playback was started.

Related live batch repair: C:\BAT\get-lyrics-for-file.btm clears REGET_ANSWER
at startup and excludes SetVarsOnly from deferred Google dispatch. This prevents
a surviving O answer from replaying a previous Google choice during metadata
probing. A verified sibling backup preserves the prior file. The interactive
Google/browser/editor workflow was not executed; screenshot causation remains
unconfirmed beyond this demonstrated stale-state path.

Existing tests/runs directories reviewed and left in place because completion
was not established. No new staging fixtures were generated.
