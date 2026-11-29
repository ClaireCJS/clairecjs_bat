# AcidWarp2030 1.9.0

Adds --ansi, a foreground terminal-only ANSiWarp session using the existing Scene engine and upstream pattern and palette code. It renders two vertical samples per cell with half-blocks and 24-bit VT colors, with a 16-color fallback. The moving ANSiWarp title italicizes ANSI where supported by the host/font. The original palette clock is independent of terminal FPS.

Supports era switches, next-pattern fades, palette cycling/favorites, speed and duration, hold/pause, geometry, information/help/FPS and frame caps. Original/enhanced comparison has a mouse-draggable divider. Q asks for Y/Enter confirmation; N/Escape cancels. Ctrl+C/Break exits immediately with console restoration. Input uses console events; screenshots and modifier keys do not dismiss it.

Terminal sessions can coexist with the graphical process. Session changes are temporary, except explicit favorite-palette saves shared with the GUI. --mode and --nits are supported with --ansi; use graphical commands and default-setting commands separately. Verified in a hidden native console: animated full-viewport patterns, palette cycling and reversal, speed/reset, duration, eras, both nits cycles, geometry, comparison and drag, FPS, pattern fade, resize, Q confirmation/cancellation, Ctrl+C/Break shutdown, restored screen/input mode, and no session INI writes. The existing graphical process remained running during these tests.

Terminal rendering is SDR and terminal-limited in resolution and cadence. Wallpaper, monitor layouts, graphical fullscreen, tray and HDR remain graphical-renderer features.
