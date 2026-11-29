# PAFPlayer V776 — lock-screen clock lease sync

**Date:** November 28, 2026  
**Active runnable:** `PAFPlayer.py`

V775's Emojimaxx review is included. This release also brings the newer
`PAFPlayer_remote_lockscreen` implementation from `src/` into the bundled
single-file player so the delivered script and editable module agree.

The client computes the current song position locally for the song's full
duration plus a two-second margin. Pushed playback changes replace the cached
payload and time anchor. This removes the old 30-second extrapolation cutoff;
clients do not need recurring status polls to keep the lock-screen clock and
timed lyrics advancing.
