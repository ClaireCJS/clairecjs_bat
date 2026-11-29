# AcidWarp 2030 v1.6.0

## Rendering

- Retains fractional pattern phases in an R32 floating-point texture alongside the original byte indices.
- Interpolates palette colors and palette animation in linear light, using smooth cubic interpolation between the familiar palette knots.
- Maps the enhanced color volume through Display P3 primaries into extended linear sRGB.
- Prefers FP16 scRGB for 2030s windows, fullscreen and wallpaper. Keeps 10-bit PQ as a fallback and handles SDR displays separately.
- Reads Windows SDR white level per output, reports monitor peak separately from the user override, and rebuilds output views after detected color-space/monitor changes.
- Corrects intermediate-decade texture uploads to use their actual field dimensions.

## Controls

NumPad Plus switches original/enhanced color while retaining the pattern and palette state. Ctrl+Alt+NumPad Plus compares original on the left and enhanced on the right with a draggable divider. Ctrl+T independently toggles output precision. Ctrl+Alt+T offers simulated 8-bit quantization. Right-click or use the tray for Display, comparison, gradient test and output information.

The selected 3000-nit target is retained. On the tested HDR display Windows reports 1499 nits peak and approximately 129 nits reference white. A manual override is a rendering target, not a luminance measurement.

## Verification

The GPU readback test at 4096 pixels produced 255 distinct original colors and 4069 enhanced FP16 colors. It verified finite output values, pixel equality between standalone pipelines and their respective halves of the split, divider position and responsiveness to a changed peak target.

The live integration suite verified NumPad Plus without a scene change, menu commands, mouse dragging, profile field dimensions, output fallback and restoration, 4K HDR scRGB fullscreen at approximately 120 fps, and three independent wallpapers across HDR and SDR monitors. See tests/reports/hdr-integration-1.6.0.txt. Tests ran on Windows 10 with an RTX 3060. Windows 11 shell compatibility and physical panel color/luminance calibration remain unmeasured.

This renderer supplies standard Windows HDR content. HDR10+ GAMING vendor signaling and dynamic metadata are not implemented. Physical connector format and bit depth are managed by Windows and the display driver. FP16 in status describes application precision.
