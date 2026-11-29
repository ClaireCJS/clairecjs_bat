# AcidWarp 2030 v1.0.0

Standalone Windows x64 release built with MSVC 14.44 and the Windows SDK. The active runnable is AcidWarp2030.exe. The archived executable is AcidWarp2030_v1.0.0.exe. Both have the SHA-256 digest AB31A5C34D3CFDCC7D86CD466B3FCAD904FE784D895D1698C6FE6D9322D30B57.

## Features

- DPI-aware, borderless fullscreen with monitor-sized buffers and window placement restoration.
- Classic 320×200 patterns, original opening bitmap and discrete palettes. Modern per-output pattern generation, interpolated palettes and HDR10/SDR selection.
- O switches eras in place with a brief label. Space fades to the next scene through black over three seconds. Classic keyboard controls and automatic palette fades are retained.
- Synchronized per-monitor live wallpaper, tray control, local single-instance commands and separately saved startup defaults.
- A BAT builder produces a self-contained executable and verifies the installed copy.

## Verification

Tested on Windows 10 Pro build 19045 with NVIDIA GeForce RTX 3060 graphics. Native Windows Graphics Capture confirmed changing pixels inside the fullscreen window. DXGI reported 3840×2160 HDR10 at 120.0 fps in fullscreen. The desktop retained its original dimensions, and leaving fullscreen restored the exact starting window rectangle.

Wallpaper reported HDR10 at 120.0 fps on the 3840×2160 monitor, SDR at 30.0 fps on one 1920×1080 monitor and SDR at 60.0 fps on the other. All three visible wallpaper windows recovered after one test-owned child window was closed. TaskbarCreated notification handling was exercised separately. These figures describe the measured intervals on this system. Panel luminance calibration and Windows 11 shell behavior require separate hardware or OS testing.

The integration suite exercised O and its timed overlay, scene continuity, the start and end of a Space fade, window restoration after wallpaper, pause/resume, saved defaults, a settings-only command, bare launch, simultaneous cold startup and repeated concurrent fullscreen commands. The final test runs are in [the integration report](../tests/reports/windows-1.0.0%20(1).txt) and [the wallpaper recovery report](../tests/reports/wallpaper-recovery-1.0.0.txt). The initial desktop GDI pixel-sampling attempt is retained in the reports directory. Windows Graphics Capture supplied the successful animation check.

[Build and operating instructions](../docs/README.md)
