# PAFPlayer V806 — Balanced floating lyrics

December 8, 2026

Floating lyric Autosize previously wrapped to the full available width, then
rejected layouts after adding outline padding. Near a line-break threshold this
made the fit test non-monotonic, so binary font-size search could settle on a
small single-row layout even though a larger wrapped layout fitted the box.

Reserve outline padding before wrapping. For each font size, use the minimum
fitting row count and balance measured row widths at word boundaries. Only a
word wider than a full row may split, at karaoke display-cluster boundaries;
joined emoji and combining marks stay intact. Bound the balancing work for
unusually large cues. Existing Autosize toggle, manual scale and justification
remain in use. Correct above-line tiny-solution spacing to use the selected
layout's reserved height instead of an out-of-scope local variable.

Actual private-runtime Pillow rendering of the reported line in a 1824x640 box:
175-pixel Segoe UI Bold, two rows, mask 1732x492, centered at (46,74):
    I’m gonna, I’m
    gonna bleed you out
The adjacent reported cue uses two rows at 210 pixels.

Verification: seven new tests exercise the actual Pillow renderer, short cues,
screenshot cue, narrow/tall and wide/short boxes, color emoji, tiny explanations,
manual scaling, word boundaries, joined clusters and bounded long-cue behavior.
Eight existing solution-color and emoji-spacing tests passed. Syntax and all
42 embedded source compilation/parity checks passed. Active/release bytes match.
The default sandbox cannot import junctioned Pillow; renderer/solution tests
were rerun successfully with the required filesystem access.

Working-root audit found no backup/staging debris. Existing unrelated test run
folders were reviewed and retained because completion was not established. No
new disposable run folders were generated. No C:\BAT files changed. No live
playback instance was restarted. Restart PAFPlayer to load the new layout.
