# PAFPlayer Waveshare 7B v1.0.0

Local build for SKU 31726, ESP32-S3-Touch-LCD-7B, 1024×600, 16 MB flash.
This build uses the existing waveshare_7b ESP-IDF configuration, with missing
lwIP and LVGL headers included and JPEG scale names matched to esp_jpeg 1.3.2.
After PlatformIO's compiler invocation failed, Ninja completed the generated
ESP-IDF build under build-tools/firmware-compile/waveshare_7b using the
project's venv310 site-packages for esptool. The app passed the partition size check.
Physical display, Wi-Fi, touch and synchronization still require hardware testing.

## USB setup and recovery

See the [numbered board photo](https://docs.waveshare.com/assets/images/ESP32-S3-Touch-LCD-7B-Source-01-ac93ec3541ded1c5518f53aa5fadf3bc.webp).
Use port 6 and select UART1 on switch 16. Hold BOOT (17) while tapping RESET
(18), then release BOOT. Recheck the port. Substitute the confirmed port for COM5.

With esptool 4.11, identify the chip and flash using
`python -m esptool --port COM5 --no-stub flash_id`. Check security settings
with `python -m esptool --chip esp32s3 --port COM5 get_security_info`.
If reads are allowed, save a unique backup with
`python -m esptool --chip esp32s3 --port COM5 --baud 460800 read_flash 0 0x1000000 factory.bin`.
Verify the size and compare a second independent read by SHA-256 before writing.
Keep backups private. Stop on protected flash or an unexpected device.

The combined image replaces the bootloader at 0, partition table at 0x8000,
intervening settings and factory application starting at 0x10000. After approval,
run `./Flash_PAFPlayer_Waveshare_7B_v1.0.0.ps1 -Port COM5` from this directory
with esptool available to py -3. For recovery on the same unprotected board,
enter download mode and use the verified full backup as the image at offset 0.

Enter the 2.4 GHz SSID and password on the touchscreen and confirm the PC address.
The display uses port 666. Check lyrics, art, touch and automatic reconnect after reboot.
