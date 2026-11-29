# AcidWarp 2030 v1.7.0

The DOS 4.10 source was retrieved from the original author's site and inspected. Its default is one palette update per normal PIT interrupt, about 18.2065 Hz. The later SDL port uses 30 ms. All decade modes now default to the DOS interval. The rendering frame cap changes presentation smoothness. Palette time and pattern hold time advance on their own clock.

Ctrl+Alt+S opens the monitor layout menu. The same choices are available under Multi-monitor in the surface and tray menus. Different gives each screen its own scene, Same shares one scene, and Span uses a virtual-desktop canvas with a viewport per monitor. Selecting a layout enables it for fullscreen as well as wallpaper. The menu is disabled when only one monitor is connected.

Ctrl+Alt+arrows moves the warp center with either the main or keypad arrows. Ctrl+Alt+plus/minus grows/shrinks it with either key set. Ctrl+Alt+Home or Ctrl+Alt+keypad 5 restores the original geometry. Ctrl+Alt+Numpad Plus is assigned to size, with Ctrl+Alt+T retained for the color comparison. Modern modes regenerate the procedural field; classic mode transforms its original raster.

Options are stored in AcidWarp2030.ini beside the EXE. Center, scale and layout save immediately. Existing registry defaults are migrated. Comments and unknown INI keys are preserved, and replacement backups are verified and archived.

Verification compared 12 seconds at 30, 60, 120 and 144 fps. Each ended at 218 palette updates with identical colors and interpolation phase. GPU readback also verified adjacent spanning viewports. Live tests on three mixed-refresh monitors verified shared seeds/scenes, independent seeds, a 7680×2160 spanning canvas, normal and fullscreen geometry commands, actual keyboard shortcuts, restart persistence and original center/scale restoration. The saved HDR target remains 1500 nits. Test reports are in tests/reports with the 1.7.0 suffix.
