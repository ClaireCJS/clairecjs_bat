# AcidWarp 2030 1.17.0

Adds **HDR nits comparison...** to the visualizer and tray right-click menus, plus `--hdr-test`. Each launch opens a Space-to-start prompt on an active HDR display. The comparison starts in single view at 600 nits.

S switches single view and columns. In single view, 1/2/3 select 600/1500/3000 nits. In columns, those keys toggle the corresponding sections and the visible sections expand equally across the screen. The last visible section stays enabled. G switches rings and grayscale ramp, and Esc closes the comparison.

Verification covered the actual tray-menu launch while the graphical visualizer continued running, the Space gate, single/column layouts, all section toggles, and exit. On the 3840-pixel-wide HDR TV, three, two, and one visible sections covered the full width with equal widths and adjacent boundaries.
