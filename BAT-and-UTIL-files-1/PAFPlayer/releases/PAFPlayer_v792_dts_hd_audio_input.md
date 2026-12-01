# PAFPlayer V792

November 30, 2026

Fix the early “Media target does not exist or is unsupported” rejection for
existing DTS-HD `.dtshd` audio files. Add `.dtshd` and `.dts` to the shared audio
extension list used by direct input, folders, playlists, searches, and drops.
The existing FFmpeg decoder and RAM-backed input remain the playback path.

The reported file was identified as DTS-HD MA, 48 kHz, eight channels, with a
17.973-second duration. Silent two-second decoding passed both from the original
file and through PAFPlayer's RAM-backed loopback source. No sound was played and
the existing player was not paused or restarted for these checks.

Four new input-resolution tests and twelve existing RAM-input, media-drop,
playlist-window, and tag-dependency tests passed. The release also synchronizes
the pre-existing editable playlist tag-editor changes into the single-file
bundle. Python syntax and all embedded-module/source parity checks passed.

This enables decoded playback; it does not implement compressed DTS-HD
bitstream passthrough. Rerun the original command using V792.

[Player manual](../docs/README.md#inline-lyric-preview)
