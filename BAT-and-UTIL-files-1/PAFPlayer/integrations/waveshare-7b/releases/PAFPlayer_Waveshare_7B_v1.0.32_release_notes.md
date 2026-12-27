# Waveshare 7B firmware v1.0.32

Lyric shadows follow individual letters so more of the album artwork shows through. The existing header layout and lower-left clock remain in place.

Backlight recovery reads the expander state and only restores registers that drift. Expander writes are spaced out to avoid overlapping transactions. This addresses a failure mode reported on the Waveshare 7B at https://github.com/waveshareteam/ESP32-S3-Touch-LCD-7B/issues/8.

Use the app image for peer updates, or the full image to provision a new board. The existing v1.0.29 screenshot helper is compatible.