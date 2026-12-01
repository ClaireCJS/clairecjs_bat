# PAFPlayer V795 — raw-SRT arrow render split

The raw-SRT preview renderer now parses the tightened timestamp format using
`➜ `, matching V793’s display change. This fixes the `not enough values to
unpack (expected 2, got 1)` error that prevented simple raw-SRT previews from
rendering.

No files under `C:\BAT` were changed by this release.
