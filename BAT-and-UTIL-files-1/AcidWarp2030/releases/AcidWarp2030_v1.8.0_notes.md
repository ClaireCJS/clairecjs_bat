# AcidWarp 2030 v1.8.0

## Console help

The executable uses a console entry point so the invoking shell waits for help to finish. Visualizer launches use a background worker and return when it is ready. Help fills the current console viewport with a five-second moving field, large ACIDWARP lettering crossing diagonally, and a second moving title. The following help is wrapped to the current console size and has color-cycling headings, Unicode decoration and an italic footer where VT processing is supported. Arrow and Page keys scroll, and other keys return to the original console screen.

The C++ source is compiled as UTF-8. Native Unicode console output avoids the malformed characters shown in the reported screenshot. Redirected help is plain UTF-8 and noninteractive.

## Explicit saves and monitor arrangements

Pattern duration is temporary until Pattern and palette > Save current pattern duration as default is selected.

For spanning layouts, center changes are temporary until Warp center and size > Save spanning center for this monitor arrangement is selected. Saved centers are keyed to connected monitor identities, positions and resolutions. The same arrangement uses the same saved center in fullscreen and wallpaper. A different arrangement gets its own section. Scale continues to save automatically. Non-spanning center changes continue to save automatically.

Use this layout on all monitors in fullscreen is now an explicit checkbox. Selecting Different/Same/Span leaves that checkbox alone. Off means fullscreen on the current monitor. On means fullscreen across all monitors with the chosen layout. Wallpaper uses all monitors in either case.

## Verification

Native console tests confirmed motion across the 120×30 viewport, a five-second intro, a help screen waiting for a fresh key, readable Unicode output, and restoration of the original screen. A CMD test verified that the next command ran only after help was dismissed. Redirected help aliases returned promptly without animation or ANSI sequences. Normal visualizer launch, status and quit were tested after the background-worker change.

Live persistence tests verified temporary duration/center changes, explicit saves, restoration after restart, separate spanning/non-spanning centers, matching centers in wallpaper and fullscreen, and the explicit fullscreen checkbox.

Reports are in tests/reports/console-help-1.8.0.txt, console-shell-1.8.0 (1).txt and manual-defaults-1.8.0 (1).txt. The terminal tests used classic Windows console APIs and CMD. TCC was not directly exercised.
