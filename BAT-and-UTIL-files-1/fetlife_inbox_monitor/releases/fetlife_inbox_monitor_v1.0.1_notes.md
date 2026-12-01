# Version 1.0.1 — December 1, 2026

Fix the orange “Inbox indicator not recognized” state caused by FetLife's
current /inbox navigation. Read the primary mail badge using its actual
data-nav--links-target attribute and Inbox (N) title, including zero and the
separate event-count variant. The mail badge is authoritative.

Load the unread filter for sender details; support current profile-slug links,
explicit age/gender labels, activity timestamps, and duplicate responsive cards.
Keep the confirmed randomized refresh formula and 1.5-second popup unchanged.

Validation: 18 offline Chromium/scheduling tests PASS. Live signed-in check PASS:
state=ok, unread=1, unique sender count=1. Full tray smoke testing from 1.0.0
passed; 1.0.1 GUI smoke testing is recorded in tests/reports.

Previous releases and verified replacement backups are preserved. The saved
login profile is retained. No C:\BAT files changed. No conversations were
opened or changed by verification.
