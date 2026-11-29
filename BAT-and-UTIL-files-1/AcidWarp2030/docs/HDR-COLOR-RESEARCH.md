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
