# PAFPlayer Waveshare 7B firmware v1.0.15

For the **Waveshare ESP32-S3-Touch-LCD-7B, SKU 31726**.

The next lyric appears below the current line when another timed lyric is available. The preview skips blank cues and follows playback as it pauses, seeks, or switches tracks. During an instrumental gap, the main view still shows **Artist - Song**. The preview disappears when there are no upcoming lyrics. It uses the saved text color and leaves space for the touchscreen controls.

## USB flashing

Use the [USB setup and recovery steps](PAFPlayer_Waveshare_7B_v1.0.14_release_notes.md#usb-flashing) with the v1.0.15 flasher and image. Replace `COM5` with the display's USB-to-UART serial port.

```powershell
.\Flash_PAFPlayer_Waveshare_7B_v1.0.15.ps1 -Port COM5 -AppOnly
```

| Use | Image | Flash offset |
| --- | --- | --- |
| Update an existing PAFPlayer display and keep saved Wi-Fi and PC address | `PAFPlayer_Waveshare_7B_v1.0.15_app.bin` | `0x10000` |
| First installation | `PAFPlayer_Waveshare_7B_v1.0.15.bin` | `0x0` |

For a first installation, run the flasher without `-AppOnly`.

## Verification

The ESP32-S3 build passed the app partition size check. The partition table matches v1.0.14. Desktop tests verified preview and fallback transitions, including pause and backward seek. Two concurrent test clients each received live playback data and artwork. The on-device preview has yet to be checked.

| Image | SHA-256 |
| --- | --- |
| Full | `13190530D0A4B441F6B1A89BBF420046B0BD50BB2CEF342E4306BD0F8A5F303B` |
| App only | `6181F2A0DB0FD5039CA061727E842BA4BAB657539B96927FED65623D09AC8932` |
