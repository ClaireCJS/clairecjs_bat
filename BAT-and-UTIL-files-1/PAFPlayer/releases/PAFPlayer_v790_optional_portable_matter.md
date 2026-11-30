# PAFPlayer V790

November 29, 2026

PAFPlayer now includes optional experimental Matter smart-home integration,
disabled by default. Enable it from the main player's local **Matter** configuration
tab or use `pafplayer --matter enable`. First enable provisions a private portable
Node runtime and pinned Matter.js dependencies. The player owns the bridge process,
routes commands through its existing control queue, and preserves private pairing
data across normal shutdowns and upgrades.

The twelve endpoints cover play/resume/pause, stop, toggle, next/previous, native
Speaker volume/mute, shuffle, relative volume, and private song favorites/ratings.
Momentary endpoints reset without executing another command. Explicitly enabled,
locally allowlisted external commands can receive bounded numeric arguments.

Google Home pairing is limited to development setup for this uncertified device.
Google requires a matching developer integration for test VID 0xFFF1 and PID 0x8000;
ordinary consumer distribution requires certification. Google Home commissioning,
voice behavior, Apple Home, and Alexa have not been tested with physical hardware.

Dependencies are Node.js 22.23.5 (official Windows ZIP, verified against official
SHA-256 checksums), @matter/main 0.18.1, and ten pinned transitive packages.
No Matterbridge, global Node/npm installation, permanent PATH modification, broker,
or cloud relay is required. The x64 Node ZIP is 35,630,346 bytes; extracted Node
is about 94.6 MiB and active Matter dependencies about 66.4 MiB.

Twenty Matter tests and 36 related player tests passed on Windows 10 x64. Tests
included actual Matter.js server startup, behavior handlers, native volume,
restart/crash recovery, local IPC, a clean private installation in a Unicode path,
idempotence, cancellation, private storage, and Recycle Bin cleanup of isolated
test data. These are not Google Home commissioning tests. All 42 embedded feature
modules match editable sources and compile.

The main player was not restarted or enabled for Matter during development.
Restart into V790, open **Matter → Enable / install**, and follow the developer
pairing procedure in the manual. BAT helpers are in `integrations/matter/`.

- [User guide and manual controller test](../docs/README.md#matter-smart-home-integration)
- [Files, privacy audit, and verification](../tests/reports/v790-matter.md)
- [Third-party notices](../integrations/matter/THIRD-PARTY-NOTICES.txt)
