# Clips4Sale preview downloader v0.13.6

Released 2026-12-08.

## ETA correction

- Removes ETA text from fixed-duration waits; the exact countdown remains visible.
- Removes the unrelated studio ETA from byte transfers and image/file scans.
- Shows an overall Studio/Category/Job ETA only after three real items have completed.
- Excludes instant already-complete and cached resume skips from rate sampling.
- Estimates from up to twenty recent real item intervals so it follows the current workload.
- Includes every real interval, so long downloads and deliberate pacing pauses affect the estimate.
- Counts forbidden-category clips once instead of advancing overall progress twice.

The overall percentage continues to count every selected item; only the ETA sampling excludes cache/resume skips.
