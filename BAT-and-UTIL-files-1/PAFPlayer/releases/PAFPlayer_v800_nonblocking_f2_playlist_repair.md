# PAFPlayer V800 — Nonblocking F2 Playlist Repair

F2 rename no longer scans and rewrites every neighboring playlist inside the
playback loop. The active playlist is still repaired before rename handling
returns; optional repairs of other playlists run serially in a bounded
background queue. The HUD notes that background work is underway and the trace
log records its completion or failure. Successor preparation is invalidated so
the next track is selected from the renamed live playlist state.

Focused tests cover immediate active-playlist repair, background-worker
responsiveness, playlist updates, and existing inline/live rename behavior.
