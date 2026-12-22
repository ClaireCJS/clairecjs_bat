# PAFPlayer Waveshare 7B firmware v1.0.14

For the **Waveshare ESP32-S3-Touch-LCD-7B (SKU 31726)** with a 1024×600 touchscreen and 16 MB flash.

The display shows album artwork, artist, song, album, and timed lyrics in its own layout. The karaoke sweep advances across each cue from left to right. **Artist - Song** fills the lyrics area during gaps and when a track lacks lyrics.

**Settings** accepts an editable PAFPlayer IPv4 address, background and text colors, and either **Rainbow** or a six-digit hex color for the sung lyric. Solid mode uses the configured text color for upcoming lyrics. Rainbow remains the default. An app-only update retains Wi-Fi and player settings. The previous default highlight migrates to Rainbow, and other saved highlight colors carry forward.

## USB flashing

In PowerShell, install esptool once with `py -3 -m pip install esptool==4.11.0`. Connect a USB data cable to the board's **USB-to-UART** port. Use the board’s UART1 selector. [Waveshare hardware guide](https://docs.waveshare.com/ESP32-S3-Touch-LCD-7B)

| Board setup | Image | Flash offset |
| --- | --- | --- |
| First installation | `PAFPlayer_Waveshare_7B_v1.0.14.bin` | `0x0` |
| Updating an existing PAFPlayer 7B installation | `PAFPlayer_Waveshare_7B_v1.0.14_app.bin` | `0x10000` |

Run the following next to the downloaded image and flasher. Substitute the actual USB serial port for `COM5`.

```powershell
.\Flash_PAFPlayer_Waveshare_7B_v1.0.14.ps1 -Port COM5
```

Add `-AppOnly` for an existing PAFPlayer installation. The combined image also writes the bootloader and partition table and resets the display's saved settings. If esptool cannot connect, hold **BOOT** while tapping **RESET**, release **BOOT**, and retry. Use `-Baud 115200` if the upload is unreliable.

## First boot

1. Enter the 2.4 GHz Wi-Fi network name and password on the display. The PAFPlayer address defaults to `192.168.0.17`, with port `666`.
2. Tap **Save**. On subsequent power-ups, the display joins Wi-Fi and opens the lyrics view automatically.
3. Tap the display to reveal the controls and open **Settings** when you want to change the PC address or colors.

## Verification

The ESP32-S3 build passed the app partition size check. The merged image contains the verified bootloader, partition table, and app. Desktop checks exercised the default rainbow sweep, custom highlight, partial-glyph clipping, and fallback text. The local PAFPlayer service returned playback data and JPEG artwork. On-device operation of this build remains unverified.

| File | SHA-256 |
| --- | --- |
| Full image | `6556B84194D597B748A83451DE52FD93F348633B7CABF2DDF823BC59F02B6D2D` |
| App-only image | `9C77FF434D3C4DED2CAF56028CB190472DAB4DDAB0F4C909037A9075223B72F4` |
