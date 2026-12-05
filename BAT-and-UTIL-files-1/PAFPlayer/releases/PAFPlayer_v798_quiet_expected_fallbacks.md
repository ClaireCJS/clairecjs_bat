# PAFPlayer V798 — Quiet Expected Fallbacks

When `--raw-srt-highlighting` cannot find an exact-stem SRT, it now continues
without the subtitle panel silently. During simple-preview interrupt cleanup,
a refused or otherwise unavailable primary-player connection is also kept off
the console; the failure remains in the playback-focus trace log.

Focused tests cover both quiet fallback paths and the bundled/source parity.
