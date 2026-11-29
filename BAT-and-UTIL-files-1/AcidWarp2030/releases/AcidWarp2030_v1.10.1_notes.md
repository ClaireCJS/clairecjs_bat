# AcidWarp2030 1.10.1

At process startup only, synchronize README.md beside the executable and docs/README.md. The newer last-write timestamp wins, preserving a verified replacement backup in backups/. Missing copies are created; identical copies are untouched; equal timestamps with different contents favor the root copy after backing up docs. Both missing means no action. A startup mutex serializes simultaneous launches. The app continues with a stderr/debug warning if synchronization fails, and will not replace existing content without a verified backup.

Build and maintenance scripts move under build/tools, as requested, with builder paths and Git ignore exceptions updated.

Both README locations now contain the complete manual. There is no polling or synchronization during a running session.

Verified in isolated executable copies: newer files in either direction, equal-timestamp tie handling, missing files, unchanged matching files, retained timestamps, backup-name collisions, refusal to overwrite when backup setup fails, eight simultaneous startups, and no synchronization during a running session. All four builders passed from build/tools, including timing and HDR GPU tests. The user's latest instruction overrides the earlier short root README convention.
