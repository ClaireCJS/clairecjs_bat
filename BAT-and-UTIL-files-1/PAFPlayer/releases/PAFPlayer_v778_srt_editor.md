# PAFPlayer V778 — SRT timing editor

**Date:** November 28, 2026  
**Active runnable:** `PAFPlayer.py`

Open the current track's SRT editor with `#edit srt` or any of the documented
aliases. The independent window has editable cue times and multiline text, a
read-only reference tab, Ctrl+Tab navigation, and controls to add or remove cues
or copy the reference lines into new cues.

F6 marks a cue start using the current track's playback position and selects the
next cue. F7 optionally marks the active cue's end. The next F6 infers an end
when F7 was skipped; the final provisional end uses the track duration. These
ends remain editable. Track changes disable timing while leaving the editor open.

The editor validates UTF-8 SRT input and output, retains line-ending style,
protects against external changes, and makes a verified, collision-safe backup
before replacing a file. Save As asks before replacing another file.
