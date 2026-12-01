# PAFPlayer V794 — simple preview cleanup sentinel

The `--simple` playback path now initializes its resume-process cleanup
sentinel before entering protected startup setup. If preview initialization
fails early, cleanup no longer raises a secondary `UnboundLocalError`; the
original diagnostic remains visible.

No files under `C:\BAT` were changed by this release.
