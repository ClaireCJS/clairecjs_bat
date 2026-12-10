# Clips4Sale preview downloader v0.13.7

Released 2026-12-09.

## Shared-browser startup recovery

- Checks shared-browser host records newest-first.
- Rejects dead owner PIDs before attempting a CDP connection.
- Sends stale host-record JSON files to the operating system Recycle Bin.
- Reports each host number, PID, remaining reuse budget, full-host result, and connection failure.
- Caps each live-host connection attempt at 1.5 seconds.
- Caps the complete reuse scan at 8 seconds before opening a fresh minimized host.
- Closes unsuccessful/full CDP connections instead of leaking them.
- Leaves browser-profile directories intact; this startup repair removes only stale host records.

This fixes the silent `Preparing the browser session` stall caused by sequentially probing old shared-browser endpoints.
