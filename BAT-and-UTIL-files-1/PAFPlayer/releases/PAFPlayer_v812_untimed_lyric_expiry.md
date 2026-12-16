# PAFPlayer V812 — untimed lyric expiry

Released December 14, 2026.

Untimed lyric cues (for example LRC or plain embedded lyrics with starts but no ending timestamps) now receive a bounded duration estimate based on their word and character count. They fade after that estimate and expire cleanly, including the final cue and long gaps before the next cue. Console lyric display, title-bar lyrics, browser timeline publication, and karaoke emphasis use the same estimate.

This does not change explicitly timed SRT/LRC cues.
