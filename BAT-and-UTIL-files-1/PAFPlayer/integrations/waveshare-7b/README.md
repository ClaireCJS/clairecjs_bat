# PAFPlayer Waveshare 7B display

Firmware for the **Waveshare ESP32-S3-Touch-LCD-7B, SKU 31726**. The 1024×600 display draws album art, artist, song, album, and a timed karaoke highlight. The lyrics area falls back to **Artist - Song** when a lyric is unavailable. The upcoming timed lyric appears underneath.

On first boot, enter your 2.4 GHz Wi-Fi details on the touchscreen. The default PAFPlayer address is `192.168.0.17` on port `666`. **Settings** lets you edit the address and choose the background, text, and sung lyric colors. The sung lyric color accepts **Rainbow** or a hex color. The screen saves your settings and resumes its lyrics view automatically on later power-ups.

The title uses the full header width and wraps onto a second line when needed. The clock sits at the lower right of the header, beside the album information. Very long titles use a smaller font to fit the available space. The title and clock use a deeper magenta.

## USB release

See [v1.0.25 flashing instructions and verification](releases/PAFPlayer_Waveshare_7B_v1.0.25_release_notes.md). Use the full image for a first installation and the app-only image for updates to an existing PAFPlayer 7B installation.

## Build

Install PlatformIO Core and run `pio run -e waveshare_7b` from this folder. The project pins the ESP32 platform, ESP-IDF, and display libraries. It reads the running PAFPlayer service over the local network, including `/api/status` and `/api/art`. The PC can use Ethernet.

[Third-party notices](THIRD-PARTY-NOTICES.md)
