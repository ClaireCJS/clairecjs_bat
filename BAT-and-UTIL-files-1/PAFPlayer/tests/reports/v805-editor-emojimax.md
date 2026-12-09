# PAFPlayer V805 — Internal editor shortcut and Emojimaxx curation

December 8, 2026

Ctrl+Alt+E opens the internal subtitle editor through the existing SRT_EDITOR_OPEN
action. Ctrl+E retains external sidecar editing; Alt+F6 and all #esrt aliases
remain available. The physical-key path requires pending focused-console input
and suppresses the queued control/printable E after handling the chord.

Son uses 👦 and daughter uses 👧. Explicit plural and possessive entries follow
the corresponding glyph, with curly and straight apostrophe support. This also
removes the malformed leading joiner previously used for both singular words.
Written, singer, volume, fool, finding and bloom now stay literal.

Verification: 22 focused tests passed, including decoded and physical-key editor
routing, unchanged Ctrl+E, retained Alt+F6, no-input gating, offspring forms,
literal TODO words, existing Emojimaxx spacing/regex and SRT editor behavior.
All 42 embedded modules compile and match their editable sources.
An initial broader run found an unrelated old V599 web-status mock missing
runtime.root (one test, three failing subcases); that fixture was not changed.

The requested TODO path C:\todo-emojimaxx stuff.txt did not exist. The actual
C:\todo-emojimaxx.txt contains exactly the six requested removals. Windows
refused its required sibling backup (PowerShell: required privilege not held),
so no TODO file content was changed and no backup was created there. All six
entries are implemented; clearing that file remains blocked by filesystem access.

Completed staging folders from this verification were archived under
archive/tests/runs. Unrelated older staging folders remain. Working roots were
audited for backup/staging debris. No C:\BAT files changed.

Restart PAFPlayer to load the updated key binding and substitutions.
