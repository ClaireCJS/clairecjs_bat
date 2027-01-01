# AcidWarp 2030 1.18.2

C now cycles forward through the eight palette families in the HDR nits comparison, and Shift+C cycles backward. The chosen palette stays frozen and shared across every visible section. A hidden section uses the current palette when restored. C and Shift+C return from the grayscale ramp to the pattern view. The prompt, Space key summary, labels, console help, and manual include the palette controls.

Verification covered forward and backward cycling, wrapping in both directions, shared grayscale across all three HDR targets, and matching captured pixels after hiding, cycling, and restoring a section. P and Backspace kept the chosen palette. The Space gate and keep-default exit also passed, and the active INI was byte-identical after testing. See tests/reports/hdr-palettes-1.18.2.txt.
