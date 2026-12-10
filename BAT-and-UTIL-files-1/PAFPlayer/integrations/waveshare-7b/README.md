# PAFPlayer Waveshare 7B display

This is the ESP32-S3 firmware for the **Waveshare ESP32-S3-Touch-LCD-7B, SKU 31726**, with a 1024×600 touchscreen and 16 MB of flash. It displays the current lyrics in its own layout alongside album art and track info. A highlight advances from left to right over each timed cue. The main text falls back to **Artist - Song** while no lyric is on screen.

The firmware joins 2.4 GHz Wi-Fi and reads the running player's local web service. On the first boot, use the touchscreen to enter your Wi-Fi settings. The PC address starts at `192.168.0.17` and can be edited under **Settings → PAFPlayer PC address**. The same screen lets you set the background, text, and sung-lyric colors with six-digit RGB hex values. The display saves changes and restarts. On subsequent power-ups it opens the display and reconnects automatically.

## Build

Install PlatformIO Core. From this folder, run `pio run -e waveshare_7b`. The build pins the ESP32 platform, ESP-IDF, and display libraries. The source uses PAFPlayer's `/api/status` and `/api/art` routes on port 666. The PC can stay on Ethernet.

See [release notes and USB flashing instructions](releases/PAFPlayer_Waveshare_7B_v1.0.0_release_notes.md) and [third-party notices](THIRD-PARTY-NOTICES.md).
