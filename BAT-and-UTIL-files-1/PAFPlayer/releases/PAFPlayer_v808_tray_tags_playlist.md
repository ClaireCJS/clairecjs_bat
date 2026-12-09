# PAFPlayer V808 — Tags and playlist in tray information

December 8, 2026

Local/remote hover cards now show effective PAFPlayer tags from the same
background attribute lookup used by the console, along with active playlist
name and track count. Keep artist/title, album, year, genre and duration. Widen
the card and reserve wrapping height for tags. Refresh a visible stationary
hover card when its facts change. Native shell tooltips prioritize compact tags
and playlist summaries within Windows' existing 127-character limit.

Track-details payloads include attribute_tags, attribute_status, playlist and
playlist_track_count. The track viewer displays this context above all tabs,
in Overview and in its Tags table alongside the unchanged full media-tag rows.
Old servers without attribute fields are labeled unavailable rather than empty.

Reset attribute data at track start; publish completed background lookups only
if the track still owns the server state. Tag/status/playlist changes send an
existing push notification so remote clients refresh without extra polling.
Remote client change detection includes these fields. No file I/O is added to
the hover drawing path. Mark-as-learned refresh uses the same publication.

Verification: six focused tests passed for hover facts, native paint text,
dynamic card height, compact tooltip content, stale-track rejection, one push
per changed attribute result, playlist-change push, remote same-song refresh,
and track-details media/attribute data. Five existing hover/menu/learned tests
passed. An unrelated historical V522 polling test cannot run because its
RemoteServer.poll_once method was retired by push transport; that test was not
changed. The existing V522 hover expectation was updated for the new fields.
All 42 embedded modules compile and match editable sources. No real playlist,
attribute file or running playback instance was modified by verification.

Release audit: working roots contain no backup/staging debris. Two unrelated
older run folders reviewed and retained because completion was not established.
No new staging folders generated. No C:\BAT files changed.
Restart the main player and remote tray clients to load this release; both
sides need the new payload/display support for complete remote information.
