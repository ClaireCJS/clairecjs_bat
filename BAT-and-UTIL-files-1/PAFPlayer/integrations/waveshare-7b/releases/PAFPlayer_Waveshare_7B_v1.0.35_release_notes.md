# Waveshare 7B firmware v1.0.35

The display retains the complete received timeline in external RAM, up to 8192 cues and 256 KiB of text. All characters appearing in the song are prepared incrementally, and their outlined shapes are shared between cues. Line changes compose the prepared characters directly, avoiding per-cue bitmap rasterization.

The RGB clock is reduced to 20 MHz to give scanout more memory bandwidth headroom. The serial command PAF_RESYNC requests a scanout restart. Existing local and swarm settings retain their formats.

Use the app binary for a peer update or the full image for a first installation. The v1.0.29 screenshot helper is compatible.