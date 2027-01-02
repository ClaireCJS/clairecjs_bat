# HDR color and tone mapping investigation

Checked 2026-11-28. This document describes the Windows HDR output path and the 1.12.0 highlight change. It does not claim to measure the TV's emitted light.

## Why the brightest colors could look pale

Before 1.12.0, the enhanced shader mapped a normalized palette value `m` to `paperWhite*m + (requestedPeak-paperWhite)*m^4`, then interpreted it as Display P3 and converted to scRGB. Selecting 3000 nits could send substantially more than the current monitor's **1499-nit Windows-reported peak**. The P3-to-scRGB conversion can also push one component beyond the requested peak. Microsoft's [Advanced Color guidance](https://learn.microsoft.com/en-us/windows/win32/direct3darticles/high-dynamic-range) warns that content beyond a display's capabilities can be clipped by Windows. This is a plausible cause of the reported washed-out colors, not an optical diagnosis.

Microsoft's [HDR tone map effect](https://learn.microsoft.com/en-us/windows/win32/direct2d/hdr-tone-map-effect) explicitly uses the content's input maximum and the display's output maximum. [DirectXTK's tone-map documentation](https://github.com/microsoft/DirectXTK/wiki/ToneMapPostProcess) also distinguishes a tone operator from the HDR transfer function. For this program, scaling the whole linear color by one brightness factor preserves its channel ratios better than separately clipping R, G, and B.

## Implemented in 1.12.0

The enhanced HDR path now uses a smooth shoulder above the Windows SDR reference white when the requested peak exceeds the display's reported maximum. For requested peak `P`, reported peak `D`, and reference white `W`, it chooses `k=(P-W)(D-W)/(P-D)` and maps a highlight `x>W` to `W+(x-W)k/(k+x-W)`. The mapping is continuous, initially has slope one, and takes `P` to `D`. A second uniform scale after Display P3-to-scRGB conversion keeps the largest positive channel within the selected output ceiling. Both steps keep the channel ratios instead of clipping channels independently.

The selected nits value remains a **request**, and `--status` reports both `reported_peak` and `mapped_peak` for each monitor. From 1.13.0, switching nits also briefly displays the Windows-reported maximum on each monitor's own view; SDR is labeled. F4 notes the mapping when the request is above the reported peak. On the tested 4K HDR monitor, Windows reports 1499 nits and 129.2 nits SDR reference white. Requests of 600, 1500, and 3000 map to 600, 1499, and 1499 nits respectively. A 3000 request can still make middle highlights brighter than a 1500 request, but its brightest output is contained. The measured presentation rate remained about 119–120 FPS at 3840×2160 in 2030s fullscreen.

The 1990s indexed palette uses the original color path. Ctrl+Alt+T still compares original on the left and enhanced on the right. The GPU readback regression verifies highlight gradation, peak containment, FP16 precision, split parity, and crossfades.

## What remains a visual judgment

The GPU readback proves encoded pixels, not physical luminance or chromaticity. Windows composition, driver settings, the TV's gamut and automatic brightness limiting can change the perceived result. Compare the same paused pattern at 600/1500/3000 nits on the real display, including pure red, green, blue, cyan, magenta, yellow and white highlights. An HDR-capable colorimeter is needed to quantify emitted peak, hue, saturation, and large-area brightness. If colors still look washed out at 1500, measure the panel's color volume before choosing a stronger color-dependent limit.

The app uses FP16 scRGB on the tested HDR monitor, not an HDR10+ metadata stream. [HDR10+ describes scene- or frame-level dynamic metadata](https://hdr10plus.org/hdr10-faq/). Microsoft's [SetHDRMetaData documentation](https://learn.microsoft.com/en-us/windows/win32/api/dxgi1_5/nf-dxgi1_5-idxgiswapchain4-sethdrmetadata) recommends tone mapping into the monitor-reported range instead of relying on swap-chain metadata delivery. The application does not generate HDR10+ dynamic metadata.

## 1.16.0 highlight and palette check

A test on the actual HDR output used Windows Graphics Capture in FP16. DISPLAY2 negotiated scRGB with 129.2 nits of SDR reference white and a Windows-reported peak of 1499 nits. The capture script paused a fixed concentric-ring pattern (ID 12) and selected the RGBW palette before changing the target. The table shows the central crop of the composited window. Peak channel is the highest scRGB component scaled by 80. The second metric is the 95th percentile of the luminance calculated from those components. The PNGs use a fixed SDR preview curve. [Microsoft's Advanced Color and capture documentation](https://learn.microsoft.com/en-us/windows/win32/direct3darticles/high-dynamic-range)

| Requested nits | Mapped ceiling | Peak channel in pattern | 95th percentile signal luminance |
| --- | ---: | ---: | ---: |
| 600 | 600 | 525.0 | 211.9 |
| 1500 | 1499 | 1275.0 | 478.4 |
| 3000 | 1499 | 1383.8 | 651.5 |

At 3000, the original side of the split peaked at 2820.0 in the sampled left crop, and the enhanced path peaked at 1383.8 at the same coordinates. The corresponding right crop agreed with the full enhanced frame. The pattern contains a limited set of intensities, so only the synthetic ramps below deliberately reach the ceiling. [Raw capture results](../tests/reports/classic-hdr-2026-12-10/AcidWarp-1.16.0/hdr-live.txt) · [HDR target and split previews](../tests/reports/classic-hdr-2026-12-10/AcidWarp-1.16.0/hdr-targets.png)

GPU readback of seven fixed ramps found that the old final channel clamp flattened the brightest red and magenta values at 3000. The new shader converts the color to scRGB before determining the peak and applies the shoulder to that peak. The whole RGB vector scales together. Across the seven ramps at 600, 1500 and 3000, the largest change in CIE xy from the midpoint to peak was below 0.0008 across scRGB and PQ. The PQ column counts shader values in an FP16 test target, before a 10-bit swap chain would quantize them. [1.15.0 GPU data](../tests/reports/classic-hdr-2026-12-10/hdr-gpu-1.15.0.csv.txt) · [1.16.0 GPU data](../tests/reports/classic-hdr-2026-12-10/hdr-gpu-1.16.0.csv.txt)

| 3000-nit ramp | Distinct top-tenth FP16 values, before → after | Distinct top-tenth PQ values, before → after |
| --- | ---: | ---: |
| Red | 4 → 338 | 2 → 93 |
| Magenta | 4 → 367 | 2 → 124 |
| White | 390 → 391 | 78 → 70 |

The two original grayscale families rendered nearly neutral with V off. With V on they gained color while keeping the black intervals. The 95th-percentile signal luminance dropped from 383.1 to 285.5 for grayscale and from 1298.5 to 1001.6 for grayscale with black. The more colorful rendering is a preference, so V remains an opt-in preview. [Vivid palette comparison](../tests/reports/classic-hdr-2026-12-10/AcidWarp-1.16.0/vivid-gray.png)

To repeat the signal checks, run `build\tools\BuildHdrTest.bat`. For live captures, build `build\tools\BuildCapture.bat` and pass its printed `CaptureTest.exe` path and a fresh report directory to `python -B tests\todo_live_capture.py`. The live script uses a separate settings file and closes the test processes after capture.

## Visual comparison and preferred target

The user reported that 1500 nits looked better than 3000 on the TV. The current INI has PeakNits = 1500. This records the user's visual preference with the active display setup. The emitted luminance and chromaticity still require an optical instrument.

The integrated comparison opens from **HDR nits comparison...** in either right-click menu and waits for Space. S switches single view and columns; entering columns restores all three targets. P advances the shared frozen pattern, and Shift+P or Backspace returns to the previous visited pattern across every visible target. Space shows the keys after starting. Q ends the comparison with an explicit choice to save a startup target or keep the current default. Version 1.18.1 verified restored frozen pixels across all three targets, including a hidden section shown again. [Backspace verification](../tests/reports/hdr-backspace-1.18.1.txt). Version 1.18.3 additionally verified Shift+P, restoration of all three columns, synchronized palettes and unchanged saved settings. [Three-column verification](../tests/reports/hdr-layout-1.18.3/results.txt)

## Physical panel check

The remaining measurement is the light emitted by the TV. An HDR-capable colorimeter or spectroradiometer positioned on the panel is required. No usable instrument was identified in the test environment.

Record the TV model, HDMI input and picture mode, along with Windows' reported peak and SDR white. With the mode fixed, measure a small central white patch at the 600, 1500 and 3000 targets and repeat with a larger white patch to record the effect of panel brightness limiting. Compare the red, green, blue, cyan, magenta, yellow and white highlight steps at each target using absolute Y and chromaticity. Record both the brightest step and intermediate steps, since a flat reading across steps indicates lost detail. The panel test should also compare the paused rings with V off and on at the same brightness setting. [VESA luminance test guidance](https://displayhdr.org/performance-criteria-cts1-1/) · [ArgyllCMS emissive measurement documentation](https://www.argyllcms.com/doc/spotread.html)
