# Bathroom lyrics display v1.0.2

The Wi-Fi radio stays awake during use. Status requests allow 4.5 seconds of socket inactivity and cover requests allow 8 seconds. After a failed cover download, decode or track check, the display retries after five seconds. Serial output records lyric changes and the dimensions of covers assigned to the display.

The app-only image targets address `0x10000` on the existing Waveshare 7B partition layout and preserves saved Wi-Fi settings.
