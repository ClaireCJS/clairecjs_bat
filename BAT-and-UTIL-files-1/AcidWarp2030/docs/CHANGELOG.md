# AcidWarp 2030 changelog

## 1.18.3

Shift+P joins Backspace for previous frozen patterns in the HDR comparison. S is visible on the opening prompt and panel labels, and entering side-by-side view restores all three nits targets. [Release notes](../releases/AcidWarp2030_v1.18.3_notes.md).

## 1.18.2

C and Shift+C cycle frozen palettes forward and backward in the HDR comparison. All visible sections share the palette, and labels identify both pattern and palette. [Release notes](../releases/AcidWarp2030_v1.18.2_notes.md).

## 1.18.1

Backspace returns to the previous visited frozen pattern in the HDR nits comparison, synchronized across all visible sections. The comparison key summary and help describe the new control. [Release notes](../releases/AcidWarp2030_v1.18.1_notes.md).

## 1.18.0

HDR comparison adds P for synchronized frozen pattern changes, Q to finish, and Space for its own key summary. The finish screen offers 600, 1500, or 3000 nits as a saved startup default with an explicit Enter-to-save action. [Release notes](../releases/AcidWarp2030_v1.18.0_notes.md).

## 1.17.0

Adds HDR nits comparison to both right-click menus and --hdr-test. Space starts the comparison, S toggles single view and columns, and 1/2/3 select targets or toggle sections that expand to fill the screen. [Release notes](../releases/AcidWarp2030_v1.17.0_notes.md).

## 1.16.0

Improves the HDR highlight shoulder so saturated colors keep their gradation near the display ceiling. Verified seven GPU color ramps, live 600/1500/3000-nit output and 4K fullscreen at 120 FPS. Adds a pinned DOS and older Windows SDL comparison for classic mode. [Release notes](../releases/AcidWarp2030_v1.16.0_notes.md).

## 1.15.0

Adds a checked Settings → Start with Windows option to the tray and surface menus. It is off by default, uses a per-user Windows Run entry, and launches with existing saved mode and fullscreen defaults. The toggle gives immediate on-screen feedback. [Release notes](../releases/AcidWarp2030_v1.15.0_notes.md).

## 1.14.0

The tray and surface menus can launch a separate ANSiWarp session in a new fullscreen Windows Terminal window. When Terminal is unavailable, ANSiWarp opens in a maximized console and requests fullscreen where supported. The current graphical decade carries over. [Release notes](../releases/AcidWarp2030_v1.14.0_notes.md).

## 1.13.0

Nits changes now show the Windows-reported maximum on each monitor's own view; the Output information menu also lists it. Adds an opt-in experimental vivid treatment for grayscale palettes in modern decades, toggled by V or the tray/surface menu. The 1990s path stays original. [Release notes](../releases/AcidWarp2030_v1.13.0_notes.md).

## 1.12.0

Adds a display-aware HDR highlight shoulder and uniform channel ceiling to reduce clipping and preserve saturated colors at high nits requests. Status/F4 now disclose the mapped peak. GPU readback verifies gradation and peak containment; 4K fullscreen still presented near 120 FPS on the tested HDR monitor. Documents AcidWarp/Lively/MilkDrop3 comparisons and identifies intentionally monochrome upstream palettes. [Release notes](../releases/AcidWarp2030_v1.12.0_notes.md).

## 1.11.1

All decade fields now fill the fullscreen output. The 1990s field remains 320×200; nondefault warp geometry is generated inside that field rather than shrinking its display area. Removes classic aspect bars and fixes the 1990s F4 field-resolution report. Verified edge coverage on a 3840×2160 monitor in 1990s through 2020s modes. Includes the 1.11.0 banner, menu, FPS and help improvements. [Release notes](../releases/AcidWarp2030_v1.11.1_notes.md).

## 1.11.0

F4 now reports preset, named resolution, HDR/SDR path, explicit swap-chain bits per color channel and nits target. F1 help uses aligned key/explanation columns, section colors and a darker backing. Adds deliberate frame-cap choices above 120 FPS plus decade and nits menu presets; decade defaults remain capped at 120. [Release notes](../releases/AcidWarp2030_v1.11.0_notes.md).

## 1.10.1

Synchronizes the root and docs README files once at startup. The newer copy wins; replacements require verified backups. Both locations now hold the complete manual. Maintained build/maintenance scripts move to build/tools with working paths and Git tracking exceptions. [Release notes](../releases/AcidWarp2030_v1.10.1_notes.md).

## 1.10.0

Adds Backspace pattern history and Settings → Time between patterns and fading. Hold and fade durations accept fixed values or random ranges with live English explanations. Experimental crossfade defaults to zero. Apply-this-run and explicit save-defaults actions are separate. Also applies PAFPlayer's folder organization: builders in tools/, legacy implementations in archive/, and current documentation in docs/. [Release notes](../releases/AcidWarp2030_v1.10.0_notes.md).

## 1.9.0

Adds --ansi: ANSiWarp renders upstream patterns and palettes as full-console terminal characters with 24-bit VT colors, italic ANSI title, compatible keyboard controls, draggable comparison, quit confirmation and clean Ctrl+C/Break shutdown. [Release notes](../releases/AcidWarp2030_v1.9.0_notes.md).

## 1.8.1

Keeps the console intro running until a console keypress, then waits separately on help. Ignores modifier and screenshot keys. The help title moves across the console in five seconds each way. [Release notes](../releases/AcidWarp2030_v1.8.1_notes.md).

## 1.8.0

Adds a five-second console-sized moving intro and scrollable color-cycling help, with console launch behavior that prevents an early shell prompt. Pattern duration and spanning centers now require explicit saves. Spanning centers are keyed to monitor arrangements, and fullscreen coverage has an explicit checkbox. [Release notes](../releases/AcidWarp2030_v1.8.0_notes.md).

## 1.7.1

Makes palette speed changes temporary until Save current palette speed as default is selected in the surface or tray menu. [Release notes](../releases/AcidWarp2030_v1.7.1_notes.md).

## 1.7.0

Restores the DOS 4.10 timing baseline and verifies frame-rate-independent animation. Adds shared and spanning monitor layouts, warp center/scale shortcuts and a human-readable INI sidecar. [Release notes](../releases/AcidWarp2030_v1.7.0_notes.md).

## 1.6.1

Right speeds up and Left slows down. Ctrl+Alt+T opens original/enhanced comparison. [Release notes](../releases/AcidWarp2030_v1.6.1_notes.md).

## 1.6.0

Completes the continuous-color HDR renderer with fractional pattern fields, linear-light palette interpolation, Display P3 color volume, FP16 scRGB output, per-monitor white levels, original/enhanced comparison and GPU readback verification. [Release notes](../releases/AcidWarp2030_v1.6.0_notes.md).

## 1.5.4

Shows the saved HDR brightness in the default-setting confirmation. [Release notes](../releases/AcidWarp2030_v1.5.4_notes.md).

## 1.5.3

Names the persistent brightness option `--set-default-nits`. The earlier `--set-nits` spelling remains accepted. [Release notes](../releases/AcidWarp2030_v1.5.3_notes.md).

## 1.5.2

Adds persistent and session HDR peak settings, Numpad Plus shortcuts and a categorized right-click menu. [Release notes](../releases/AcidWarp2030_v1.5.2_notes.md).

## 1.5.1

Adds Scroll Lock pattern hold with startup-state handling. [Release notes](../releases/AcidWarp2030_v1.5.1_notes.md).

## 1.5.0

Adds five resolution and refresh profiles, HDR/10-bit comparison and animated terminal help. [Release notes](../releases/AcidWarp2030_v1.5.0_notes.md).

## 1.4.2

Shows the active era on startup and accepts additional help aliases. The five-decade rendering upgrade remains in progress.

## 1.4.1

Status queries exit without opening a modal dialog when no console is available, and time out sooner if the running visualizer is unresponsive. [Release notes](../releases/AcidWarp2030_v1.4.1_notes.md).

## 1.4.0

Shows brief upper-left control feedback and adds F4 pattern and palette information. [Release notes](../releases/AcidWarp2030_v1.4.0_notes.md).

## 1.3.0

Adds on-screen help, measured FPS, frame-cap adjustment, reversible palette cycling and saved favorite recall. [Release notes](../releases/AcidWarp2030_v1.3.0_notes.md).

## 1.2.0

Focused Alt+D starts independent wallpaper on each monitor. The tray’s Return to windowed command restores the original window placement. [Release notes](../releases/AcidWarp2030_v1.2.0_notes.md).

## 1.1.0

Left/Right control palette speed. Up/Down adjust automatic pattern duration. Added five speed reset shortcuts and corresponding tray controls with current values. [Release notes](../releases/AcidWarp2030_v1.1.0_notes.md).

## 1.0.0

First standalone x64 release. Adds borderless fullscreen, classic and modern rendering, HDR10, timed pattern fades, all-monitor wallpaper, tray control, same-executable commands and persistent defaults. [Release notes](../releases/AcidWarp2030_v1.0.0_notes.md).
