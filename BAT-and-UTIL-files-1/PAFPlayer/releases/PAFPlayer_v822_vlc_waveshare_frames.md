# PAFPlayer V822 — VLC video stills on the Waveshare

While VLC plays a local video, PAFPlayer samples a JPEG from its current playback position about every five seconds. The Waveshare shows it as background artwork with independently timed subtitles. A seek triggers an early refresh, and stopping VLC returns the display to music. Video stills also work for movies without a supported subtitle track.

This uses FFmpeg and the same VLC loopback setup as V821. The Waveshare's existing firmware receives the stills through its artwork endpoint. See [setup](../docs/README.md#vlc-movie-subtitles-on-the-waveshare).

Use V823 for compatibility with older FFmpeg builds.
