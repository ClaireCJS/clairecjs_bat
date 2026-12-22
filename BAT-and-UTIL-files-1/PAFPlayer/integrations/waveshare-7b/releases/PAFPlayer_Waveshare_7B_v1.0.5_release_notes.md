# Bathroom lyrics display v1.0.5

The display buffers up to 32 upcoming cues within a 3 KiB text budget. Its 50 ms display timer advances the lyric locally while HTTP requests and cover decoding run. Lyric changes report the scheduled cue, estimated playback position, difference in milliseconds and board uptime on the USB serial port.

With PAFPlayer V817, the cover endpoint supplies a baseline JPEG sized for the 296-pixel artwork area. Install the app image at `0x10000`.
