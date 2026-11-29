# PAFPlayer V779 — live lyric reload

**Date:** November 28, 2026  
**Active runnable:** `PAFPlayer.py`

- A track-scoped background monitor checks the selected SRT/LRC for changes
  about every two seconds while a recognized text editor process is running.
  File detection and parsing stay off the playback thread. The last good cues
  remain in place when a file is unreadable or contains no valid timed lyrics.
- The internal SRT editor sends its saved text directly to the monitor; merely
  opening it does not cause file polling. The playback owner applies the update
  to its shared karaoke timeline, artwork, and web views. A changed timeline
  sends a remote change event so tray clients can fetch it through the phone tree.
- Emojimaxx leaves `writes` and `polish` literal.

Detection is based on process names and does not prove an editor has the
currently playing track's file open. Unsaved external or internal editor buffers
are not read; save the file to publish a change.
