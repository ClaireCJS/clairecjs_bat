# AcidWarp 2030 1.18.0

The HDR nits comparison now supports P to advance through all 40 frozen AcidWarp patterns. Every visible section shares the pattern, seed, and frozen palette. New fields for all visible sections are prepared before presenting the change.

Space opens and hides the comparison's own key summary after the initial Space-to-start prompt. Q or Esc ends the test and opens a choice of 600, 1500, or 3000 nits. Enter explicitly saves the selected target as the startup default in [Display] PeakNits. Q or Esc at that screen keeps the existing default.

Verification used an isolated executable and INI. It covered the Space gate, multiple shared pattern advances across three sections, stable captured pixels, the key overlay, returning from the gradient to a new pattern, and both save and keep paths. The active installation's INI matched its original bytes after testing. Saved capture previews and test results are under tests/reports/hdr-visual-1.18.0 (2).
