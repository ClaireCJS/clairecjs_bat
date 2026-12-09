# PAFPlayer V807 — Tray Mark as learned

December 8, 2026

Add Mark as learned to the main tray and --tray-only right-click menus.
The main tray queues MARK_SONG_LEARNED in the main player's playback owner.
A remote tray queues a network mark_learned request to its connected server;
the verified-owner /api/remote-tray/action route translates it to the same
MARK_SONG_LEARNED action. No local client path or editor launch is performed.

The existing main-player learned workflow remains responsible for its brief
extra-tag prompt, saving learned to attrib.lst, refreshing attributes/history,
and opening attrib.lst with foreground restoration. Thus the editor opens on
the main server computer, including requests made from another computer.
The local menu requires a current audio track; the remote menu requires a
connected V807-or-newer server with a current track. Server and tray clients
must be restarted/updated to receive their respective changes.

Verification: four new tests cover local menu enablement/owner-only routing,
remote menu/version/connection gating, remote command queuing without launching
an editor, verified-owner transport and the actual server route branch with
valid/stale identities. Four existing tray click/routing tests passed. Tests
mock the final action queue and editor launcher, so they do not mark any live
track or modify a user's attrib.lst. All 42 bundled modules compile and match
editable sources; active/release bytes match.

Release audit: working roots have no backup/staging debris. Two pre-existing
run folders reviewed and left in place because their completion was not
established; this verification created no staging directories. No C:\BAT files
changed. No live playback instance was restarted.
