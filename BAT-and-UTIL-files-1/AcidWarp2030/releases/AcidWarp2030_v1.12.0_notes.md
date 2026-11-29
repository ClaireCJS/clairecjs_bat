# AcidWarp2030 1.12.0

The enhanced HDR renderer now rolls highlights smoothly into the display peak reported by Windows, then scales a color uniformly if the Display P3-to-scRGB conversion would push one channel beyond that ceiling. This aims to retain highlight gradation and saturated hues at high nits requests instead of leaving out-of-range values for the compositor to clip. The original 1990s indexed palette and the original side of the comparison are unchanged.

`--status` reports `reported_peak` and `mapped_peak` per monitor. F4 mentions the mapping when a request is above the reported peak. On the tested 3840x2160 HDR monitor, Windows reports 1499 nits: 600, 1500, and 3000 nits requests map to ceilings of 600, 1499, and 1499 respectively. The 3000 setting can still produce brighter middle highlights than 1500. The physical panel response is not measured by this release.

Research is in docs/HDR-COLOR-RESEARCH.md and docs/COMPARISON-RESEARCH.md. The surveyed upstream palette source explains why some deliberately grayscale palettes stay one-color even with HDR. This release does not add new palette families or HDR10+ dynamic metadata.

Verification: Windows x64 build and GPU readback test passed. GPU tests covered highlight gradation, peak containment, FP16 output, comparison split, and linear FP16/PQ crossfades. A 2030s fullscreen smoke test on the 3840x2160, 120 Hz HDR monitor presented about 119-120 FPS with the new mapping. The three nits presets reported their expected mapped peaks. Visual color-volume judgment still needs a real display comparison or colorimeter.
