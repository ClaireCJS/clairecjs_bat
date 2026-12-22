# PAFPlayer Waveshare 7B firmware v1.0.18

For the **Waveshare ESP32-S3-Touch-LCD-7B, SKU 31726**.

Capture a 1024×600 JPEG from the display's last rendered framebuffer using the USB-to-UART port. The command runs only over USB serial and does not start a network screenshot service.

```powershell
py -3 .\Capture_PAFPlayer_Waveshare_7B_v1.0.18.py COM5 waveshare-screen.jpg
```

The capture helper needs pyserial. The destination must be a new filename.

## USB flashing

Use the [USB setup and recovery steps](PAFPlayer_Waveshare_7B_v1.0.14_release_notes.md#usb-flashing) with the v1.0.18 flasher and image. Replace `COM5` with the display's USB-to-UART serial port.

```powershell
.\Flash_PAFPlayer_Waveshare_7B_v1.0.18.ps1 -Port COM5 -AppOnly
```

| Use | Image | Flash offset |
| --- | --- | --- |
| Update an existing PAFPlayer display and keep saved Wi-Fi and PC address | `PAFPlayer_Waveshare_7B_v1.0.18_app.bin` | `0x10000` |
| First installation | `PAFPlayer_Waveshare_7B_v1.0.18.bin` | `0x0` |

For a first installation, run the flasher without `-AppOnly`.

## Verification

The ESP32-S3 build passed the app partition size check. The partition table matches v1.0.17. The firmware includes the USB framebuffer capture command. Use the capture helper to verify the result on the display.

| Image | SHA-256 |
| --- | --- |
| Full | `99DA66D1D856C4ECE892AB910CDE1823BCD3AA0FDAF3EF363EAC0BB35A302B90` |
| App only | `A2B39632340422C3FF99C2E206473827CFB13BC12013F16BDD77C373B6AF3852` |
