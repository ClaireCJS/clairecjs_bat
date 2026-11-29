# PAFPlayer V777 — reverse fractional progress edge

**Date:** November 28, 2026  
**Active runnable:** `PAFPlayer.py`

Backwards playback already placed whole progress-bar segments on the correct
side, but its fractional boundary still used a left-growing glyph. Reverse mode
now selects the complementary one-eighth block and swaps its foreground and
background colors, so the partial fill grows from the right edge too. The same
mirroring helper is used for normal, beat-glow, and layered-color rendering.
