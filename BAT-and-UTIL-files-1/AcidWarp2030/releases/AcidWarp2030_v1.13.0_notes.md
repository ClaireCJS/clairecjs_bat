# AcidWarp2030 1.13.0

A nits change now shows the selected target and the maximum luminance Windows reports for the monitor displaying that view. Alt+N, Ctrl+Alt+N, the tray/surface preset menu, and a live `--nits` command use this feedback. SDR views say SDR. The Output information menu also lists each monitor's reported maximum. This metadata is not a measurement of emitted light.

V and **Pattern and palette → Vivid grayscale palettes** toggle an experimental tint for the upstream grayscale and grayscale-with-black palette families, including their lightning variants. It is off by default and temporary. It applies to modern decades only; the 1990s path and original side of split comparison remain unchanged. ANSiWarp supports V as well.

Verification: Windows x64 build; HDR GPU readback; console help and ANSiWarp tests; live second-invocation nits and V control; a composed-window capture of the nits popup; and paused grayscale before/after captures. The modern images differ; the 1990s pixels were identical with V on and off. See [the capture report](../tests/reports/vivid-gray-1.13.0.txt).

Physical HDR brightness and color-volume measurements remain open. The current renderer uses FP16 scRGB on the tested HDR output and does not emit HDR10+ dynamic metadata. The older SDL executable still needs a pinned visual comparison fixture.
