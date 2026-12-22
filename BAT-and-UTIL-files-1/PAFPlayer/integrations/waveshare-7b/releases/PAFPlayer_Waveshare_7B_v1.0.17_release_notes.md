# PAFPlayer Waveshare 7B firmware v1.0.17

For the **Waveshare ESP32-S3-Touch-LCD-7B, SKU 31726**.

The artist, title, and album stay in a fixed header above the lyrics. The header uses the saved background color so artwork changes can't redraw through the text. Long titles leave room for the Settings button, and embedded line breaks stay on a single row. The panel uses a 26 MHz pixel clock to give display scanout more time while artwork and lyrics are being drawn. [Espressif RGB display guide](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/lcd/rgb_lcd.html)

The playback worker stores its timing buffer in PSRAM and uses a smaller internal stack. This addresses the startup allocation failure found during v1.0.16 reboot testing.

## USB flashing

Use the [USB setup and recovery steps](PAFPlayer_Waveshare_7B_v1.0.14_release_notes.md#usb-flashing) with the v1.0.17 flasher and image. Replace `COM5` with the display's USB-to-UART serial port.

```powershell
.\Flash_PAFPlayer_Waveshare_7B_v1.0.17.ps1 -Port COM5 -AppOnly
```

| Use | Image | Flash offset |
| --- | --- | --- |
| Update an existing PAFPlayer display and keep saved Wi-Fi and PC address | `PAFPlayer_Waveshare_7B_v1.0.17_app.bin` | `0x10000` |
| First installation | `PAFPlayer_Waveshare_7B_v1.0.17.bin` | `0x0` |

For a first installation, run the flasher without `-AppOnly`.

## Verification

The ESP32-S3 build passed the app partition size check. The partition table matches v1.0.16. A desktop LVGL render check confirmed stable header pixels during lyric redraws, next-line preview changes, and artwork swaps. It also checked the title bounds against the Settings button. The app-only flash on the Waveshare preserved the settings partition byte for byte. Four repeat boots reached the saved PAFPlayer, drew lyrics and cover art, and logged no status errors. The physical panel's motion requires visual confirmation.

| Image | SHA-256 |
| --- | --- |
| Full | `0AC150CC7E9F71E0D8798D0A55CD662A1362B310C8EEEE4C4724E781342D14F8` |
| App only | `650028042650091442A2F096E055413AF50AED663D6BD3807C8651F884FEDDD7` |
