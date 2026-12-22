# PAFPlayer Waveshare 7B firmware v1.0.16

For the **Waveshare ESP32-S3-Touch-LCD-7B, SKU 31726**.

Startup testing found that this version can fail to start its PAFPlayer connection worker. Use v1.0.17 for the title fix and the startup correction.

The artist, title, and album stay in a fixed header above the lyrics. The header uses the saved background color so artwork changes can't redraw through the text. Long titles leave room for the Settings button, and embedded line breaks stay on a single row. The panel uses a 26 MHz pixel clock to give display scanout more time while artwork and lyrics are being drawn. [Espressif RGB display guide](https://docs.espressif.com/projects/esp-idf/en/stable/esp32s3/api-reference/peripherals/lcd/rgb_lcd.html)

## USB flashing

Use the [USB setup and recovery steps](PAFPlayer_Waveshare_7B_v1.0.14_release_notes.md#usb-flashing) with the v1.0.16 flasher and image. Replace `COM5` with the display's USB-to-UART serial port.

```powershell
.\Flash_PAFPlayer_Waveshare_7B_v1.0.16.ps1 -Port COM5 -AppOnly
```

| Use | Image | Flash offset |
| --- | --- | --- |
| Update an existing PAFPlayer display and keep saved Wi-Fi and PC address | `PAFPlayer_Waveshare_7B_v1.0.16_app.bin` | `0x10000` |
| First installation | `PAFPlayer_Waveshare_7B_v1.0.16.bin` | `0x0` |

For a first installation, run the flasher without `-AppOnly`.

## Verification

The ESP32-S3 build passed the app partition size check. The partition table matches v1.0.15. A desktop LVGL render check confirmed stable header pixels during lyric redraws, next-line preview changes, and artwork swaps. It also checked the title bounds against the Settings button. The physical panel's motion requires visual confirmation.

| Image | SHA-256 |
| --- | --- |
| Full | `C0B05A0EDA277587AD51CC2981AECCBC82154F80BDB8C3DF903D5CD7369CC043` |
| App only | `FDDB11BB847FE4DBA90C201435B385D8F3879D93FF90D064EFAA759EC8600692` |
