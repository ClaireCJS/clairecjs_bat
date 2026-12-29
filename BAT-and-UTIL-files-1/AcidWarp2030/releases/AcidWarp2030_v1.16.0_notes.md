# AcidWarp 2030 1.16.0

The enhanced HDR renderer now rolls off the brightest channel after accounting for wide-gamut color conversion. This keeps saturated red and magenta highlights from flattening at high targets. At a 3000-nit target on the 1499-nit display configuration, GPU readback found 338 red and 367 magenta values in the brightest tenth of their FP16 ramps. Version 1.15.0 had four distinct values in each. Across seven ramps, the greatest chromaticity drift was below 0.0008 in CIE xy. The live scRGB capture covered 600, 1500 and 3000 nits. Fullscreen presented at 120.0 FPS at 3840×2160. [HDR findings](../docs/HDR-COLOR-RESEARCH.md) · [Fullscreen result](../tests/reports/classic-hdr-2026-12-10/AcidWarp-1.16.0/fullscreen.txt)

The pinned classic comparison fixes five patterns at 320×200 and includes palette cadence and fade snapshots. Current classic indices matched the DOS source for the five sampled patterns. The older SDL 1 executable also passed a live animation, pause and next-pattern check. [Comparison results](../docs/COMPARISON-RESEARCH.md)

The V option remains a preference. Both tested grayscale palettes gain color and preserve black regions, with lower measured signal luminance in the sampled frame. The remaining HDR task is measuring the TV's emitted luminance and chromaticity with an optical instrument.
