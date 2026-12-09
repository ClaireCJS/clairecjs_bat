# Clips4Sale preview downloader v0.13.4

Released 2026-12-08.

## Browser-profile housekeeping

- Checks disposable `.browser-profile-runs` folders once every 24 hours.
- Links newly created concurrent profiles to their durable job-history rows.
- Recycles an inactive profile when its linked job is complete.
- Recycles any other inactive profile after 21 days, including legacy unmarked profiles.
- Protects live downloader PIDs and browser processes whose command line uses the profile.
- Conservatively protects Chromium-locked folders when process inspection is unavailable.
- Uses `send2trash` exclusively and never falls back to permanent deletion.
- Keeps cleanup interval, maximum age, and enable/disable controls in the portable config.

The cleanup is non-blocking: an inspection or Recycle Bin failure is reported, while the
requested download continues normally.
