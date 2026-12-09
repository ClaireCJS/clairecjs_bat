# Clips4Sale preview downloader v0.13.5

Released 2026-12-08.

## Non-disruptive browser windows

- Removes every automatic `bring_to_front()` call from Clips4Sale navigation.
- Starts headed Clips4Sale, shared, retained, and FetLife browser windows minimized.
- Requests Windows `SW_SHOWMINNOACTIVE` for directly launched browser processes.
- Watches browser startup for five seconds and restores the previously focused window if a downloader-owned browser takes focus.
- Identifies the offending browser by its downloader-owned `--user-data-dir`, so unrelated browser windows are not minimized or refocused.
- Stops monitoring quickly, allowing the user to select the browser normally for login or inspection.

The focus guard is best-effort on Windows and does nothing in headless or redirected-output sessions.
