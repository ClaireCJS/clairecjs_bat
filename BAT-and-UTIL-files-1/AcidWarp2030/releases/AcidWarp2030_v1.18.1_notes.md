# AcidWarp 2030 1.18.1

Backspace now retraces visited frozen patterns in the HDR nits comparison. All visible sections share the restored pattern, seed and frozen palette. A hidden section uses the current shared pattern when shown again. At the start of the test, Backspace keeps the initial pattern visible. P and Backspace both return from the gradient to the pattern.

Verification compared captured pixels after P/P/Backspace/Backspace in all three target sections and after hiding and restoring a section. The earlier frozen images were restored. The Space gate, first-pattern behavior and keep-default exit path were also exercised.
