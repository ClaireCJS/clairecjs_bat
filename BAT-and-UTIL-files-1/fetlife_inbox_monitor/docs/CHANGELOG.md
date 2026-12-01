# FetLife Inbox Monitor 1.2.0 — December 1, 2026

Add independent woman, man, and other/unknown pulse periods. Settings shows
three animated sample icons that react before Save; the real tray icon changes
only on Save. Migrate the existing single pulse period to all three settings.
Change the batch launcher to start the windowed Python process and release its
console. Appearance remains in the project root and contains no private data.

Verification: 18 inbox tests, 5 appearance/migration tests, and the offline
tray smoke test passed. Saved browser login and inbox selectors are retained.

# FetLife Inbox Monitor 1.1.0 — December 1, 2026

Add tray Settings for pulse period, brightness change, and configurable woman,
man, and other/unknown colors. Defaults: pink, purple, red. A woman or man
color is selected only from an explicit gender marker in the inbox row.
Login, network, and page gathering problems now show a bright yellow F.
Appearance preferences are saved beside the launcher in a dedicated INI file
containing no private account or message information. Existing preferences
are backed up and verified before replacement.

Validation: 18 Chromium parser/timing tests, 3 appearance/privacy tests, and
the offline tray smoke test passed. FetLife's live inbox selector had been
verified for version 1.0.1; this release retains it.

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

# Version 1.0.0 — December 1, 2026

Initial Windows tray monitor with dedicated login browser and persistent session;
local badge checks, randomized calendar-adjusted refreshes, pause and readable
status/countdown; red/magenta devil-tail F pulse and 1.5-second custom popup;
sender metadata when exposed by the inbox; explicit unknown-page warnings.

Formula confirmed by Claire: random(8,68) + day_of_year/100 + 4*month/12.
Offline verification is recorded in tests/reports. Live signed-in FetLife
selectors and real sender/gender availability still require account verification.
No C:\BAT files were changed. No messages are sent by the monitor.
