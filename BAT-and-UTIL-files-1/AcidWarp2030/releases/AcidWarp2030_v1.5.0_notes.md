# AcidWarp 2030 v1.5.0

Alt+O cycles the 1990s through 2030s profiles. O switches between the earliest and latest. Each profile sets its pattern resolution and frame-rate cap. The 2020s requests 10-bit SDR and the 2030s requests 10-bit HDR10 when the output supports it.

Ctrl+T toggles 10-bit output. Ctrl+Alt+T overlays a draggable divider comparing simulated 8-bit quantization on the left with the active output on the right. The split is a simulation within the same swap chain. HDR10+ metadata is not produced.

Interactive command-line help has a two-second ANSI animation and waits for a key. Redirected help is noninteractive. The installed rendering system retains AcidWarp's 256-entry palette. Later decades interpolate palette states but do not introduce a full independent 24-bit or 30-bit palette.

Tested compilation and five Alt+O transitions on an isolated desktop. Individual output formats, divider dragging, and terminal animation require further visual verification.
