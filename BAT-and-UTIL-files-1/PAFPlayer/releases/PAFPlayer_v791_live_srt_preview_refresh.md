# PAFPlayer V791 — live SRT preview refresh

When the background lyrics monitor notices that the current SRT changed on
disk, it now sends the parsed cues and the exact stable text read from disk to
the playback owner. The owner continues to refresh the running karaoke,
artwork, web timeline, and connected clients, and now also rebuilds and
force-renders the inline raw-SRT preview from that same text.

If the changed file produces a different compact layout, the inline playback
area is reflowed before rendering. If the new SRT is temporarily unreadable,
the last good raw preview remains in place and a short notice explains that the
preview refresh was skipped.

No files under `C:\BAT` were changed by this release.
