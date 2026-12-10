# Clips4Sale preview downloader v0.13.8

Released 2026-12-09.

## Visible browser-preparation progress

- Adds a colored fixed-row progress bar for the shared-browser reuse scan.
- Shows the current host number, total host count, and remaining eight-second scan budget.
- Shows allocation-lock waiting as progress toward the 120-second hard limit.
- Shows fresh-browser startup as progress toward the 60-second hard limit.
- Keeps the normal overall job bar visible on the row below.
- Keeps dead, invalid, full, successful, and failed host results in the run log.

Browser preparation should therefore never appear frozen even while another instance or browser endpoint is being checked.
