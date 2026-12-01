# AcidWarp 2030 user manual

## README synchronization

AcidWarp checks README.md beside its executable and docs/README.md once at process startup, including help/status/ANSiWarp invocations. The newer last-write timestamp replaces the older copy. Before replacing an existing file, it creates and verifies the required sibling replacement backup, then preserves that backup in backups/. A missing copy is created from the other; when both are missing, neither is generated. Identical contents are left untouched. If timestamps tie but contents differ, the root copy wins and the docs copy is backed up. A startup mutex serializes simultaneous launches. Synchronization errors are reported to stderr/debug output and leave AcidWarp usable; replacement is refused if its backup cannot be verified. No changes are monitored during the running session.

Both locations contain this complete manual. Local file paths in the text are relative to the project root, regardless of which copy you are reading.

## Run

Launch the top-level AcidWarp2030.exe on 64-bit Windows 10 or 11 with a D3D11-capable graphics adapter. It uses the system DirectX libraries and statically links its C++ runtime. One primary process runs in each interactive login session. Right-click or left-click the tray icon for presentation, era, pause, next pattern, **Launch ANSiWarp**, and quit.

## ANSiWarp terminal mode

Run `AcidWarp2030.exe --ansi` to explore the real upstream AcidWarp patterns and palettes entirely as terminal characters. This is a foreground console session, independent of the graphical process, and can run beside it. From the tray or app-surface menu, **Launch ANSiWarp (fullscreen terminal)** starts another copy in a new Windows Terminal window, fullscreen, at the current graphical decade. If `wt.exe` is unavailable or cannot start, it opens a separate maximized Windows console and requests its fullscreen mode; hosts that refuse fullscreen stay maximized. Q asks for confirmation in ANSiWarp; Ctrl+C or Ctrl+Break exits immediately. The graphical copy keeps running.

ANSiWarp does not create a visualizer window or tray icon, forward commands to the GUI, or save session settings. Use `--mode 1990s` (or another decade) and optionally `--nits` to select initial session values. Other startup, default-setting and GUI-control flags must be used separately.

The full console viewport renders colored half-block characters, two vertical samples per character cell. VT-capable terminals receive 24-bit RGB foreground/background colors and an ANSiWarp title with italic ANSI where the terminal font supports italics. Older consoles fall back to 16 colors. The large ANSiWarp title moves one character at a time over the actual warp. Resize the terminal to change its detail level. Palette motion retains the original approximately 18.2 Hz clock independently of terminal rendering cadence; later decades interpolate spatial colors and palette motion. A terminal's cell dimensions, processing speed and font limit detail and achievable FPS. Terminal output uses SDR; nits shortcuts cannot enable HDR or 10-bit terminal output.

Space/N fades to the next pattern; Backspace returns to the previous pattern. O/Alt+O switch eras. C/P and Shift+C/P cycle palettes; K chooses a random palette. Alt+C/P recalls the same favorite as the GUI, and Ctrl+Alt+C/P explicitly saves it. Left/Right change speed, Up/Down change pattern duration, =/NumPad5/modified F1 reset palette speed, Pause pauses, and L/ScrollLock hold patterns. ScrollLock already enabled at launch is ignored until toggled off/on. Ctrl+Alt arrows/keypad, +/- and Home/keypad5 move, resize and reset the warp. NumPad+ toggles original/enhanced rendering; Ctrl+Alt+T compares both sides, with a left-draggable divider. F4 shows pattern/palette information, F5 shows measured terminal FPS, and brackets change its frame cap. ?/F1 toggles terminal key help; right-click also opens that summary when the terminal passes mouse events. The terminal host may reserve some shortcuts or mouse gestures.

Q opens an in-terminal quit confirmation: Y/Enter exits, N/Escape cancels. Other keys never dismiss the visualizer. Ctrl+C and Ctrl+Break exit immediately and restore the prior console buffer and input mode. Alt, PrintScreen and other modifier-only events do not dismiss it. Fullscreen, wallpaper, multi-monitor and high-precision HDR controls explain their graphical-renderer requirement; use the terminal host's fullscreen command for terminal fullscreen.

## Pattern transition settings

Right-click the app surface or tray icon, then choose **Settings → Time between patterns and fading...**. There are three independent controls:

- **Time between patterns:** how long a pattern is held before automatic advance; default 20 seconds.
- **Fade length:** the full fade out through black and fade in, with the pattern changing at the midpoint; default 3 seconds. Zero changes immediately.
- **Crossfade (experimental):** default 0 (disabled). A value above zero replaces the fade through black with an overlapping image blend of that duration. The graphical renderer blends a frozen outgoing frame into the incoming animated pattern. Overlays in that outgoing frame may briefly blend too. It needs an additional frame-sized GPU texture per view. Recreating a display view during a crossfade can cut directly to the incoming image.

Enter a fixed number of seconds or a range such as `10-30`. The explanation updates immediately to **Random fade length between 10 and 30 seconds**. A fresh duration is sampled for each transition; range endpoints must be ordered. Pattern hold accepts 1–3600 seconds (rounded to whole seconds); fade and crossfade accept 0–3600 seconds, including decimals. **Apply this run** changes the current session; **Save defaults** applies and saves all three fields to `[Animation]` in the INI sidecar using `PatternHoldSeconds`, `FadeSeconds` and `CrossfadeSeconds`. Cancel leaves settings unchanged. In-progress transitions finish with the duration already chosen.

Backspace goes to the previous pattern, not a previous decade. It restores the original pattern seed and saved palette state, using the selected transition style. Each independent monitor has its own history. A transition already in progress must finish before another forward/back request is accepted. ANSiWarp supports Backspace and reads the same saved transition settings at launch; configure them from the graphical Settings menu or the INI sidecar.

## Decade modes

O switches between 1990s and 2030s. Alt+O cycles all five decades. The pattern fields are 320×200, 1024×760, 1280×720, 1920×1080 and current output size. These dimensions set pattern detail: every field fills the fullscreen output, including a 4K monitor, without changing its display mode or leaving borders. On a widescreen monitor, 1990s pixels stretch horizontally to cover the screen. Default frame caps are 30, 30, 60, 60 and 120 fps respectively. The 1990s image uses discrete indexed colors. Later modes use interpolated palette animation. 2020s requests a 10-bit SDR swap chain. The 2030s profile prefers FP16 scRGB, which Windows composes to the active monitor's HDR signal. Its enhanced HDR highlights now roll smoothly into the monitor-reported peak, keeping gradation and color ratios instead of relying on display clipping. A 10-bit PQ path is available as a fallback. SDR displays receive a bounded SDR rendering.

NumPad Plus switches between the original and enhanced color pipelines. Ctrl+Alt+T compares original on the left with enhanced on the right. Ctrl+T toggles high-precision output; Ctrl+Alt+T also shows the original/enhanced comparison. The simulated 8-bit comparison is available in the Display menu. Drag the vertical divider with the left mouse button. Check --status for the actual output path, reported peak and mapped peak. HDR10+ dynamic metadata is not generated.

## Controls

| Control | Effect |
|---|---|
| Alt+O | Cycle decade modes. |
| NumPad Plus | Toggle enhanced color. |
| V | Toggle an experimental vivid tint for the original grayscale palette families in modern decades. Off by default; 1990s mode and the original half of comparison remain unchanged. |
| Ctrl+Alt+S | Open the Multi-monitor layout menu. |
| Ctrl+Alt+Arrows | Move the warp center. Normal arrows and keypad 4/6/8/2 work. |
| Ctrl+Alt+Plus / Minus | Grow / shrink the warp. Main keyboard and keypad work. |
| Ctrl+Alt+Home / Ctrl+Alt+Numpad 5 | Restore the original center and scale. |
| Ctrl+T / Ctrl+Alt+T | Toggle high-precision output / compare original with enhanced rendering. |
| O | Change era in the current scene. A brief overlay names the selected era. |
| Alt+N / Ctrl+Alt+N | Cycle session HDR peak target: 1500/3000 nits or 600/1500/3000 nits respectively. Each monitor briefly shows its own Windows-reported maximum. Does not save a default. |
| Space or N | Go to the next pattern using the configured fade or experimental crossfade. The default fade is three seconds total. Holding Space requests one change. |
| Backspace | Return through up to 64 previously visited patterns, restoring their seed and saved palette state. History is kept for this run only. |
| Alt+Enter | Enter borderless fullscreen on the window's monitor, or restore its previous window placement. |
| Alt+D | With the visualizer focused, give every monitor its own wallpaper. Choose **Return to windowed** in the tray menu to restore the original window, or use --windowed. |
| ? / F1 | Toggle the on-screen keyboard summary. Modified F1 speed resets remain available. |
| F4 | Toggle a two-line display banner showing decade preset, render resolution (4K/1080p/720p where applicable), pattern, palette, HDR/SDR mode, swap-chain bits per color channel and nits target. Cable bit depth is controlled by Windows and the driver. |
| F5 | Toggle measured presentation FPS in the upper right. |
| [ / ] | Lower / raise the frame cap by 10 fps, from 10 to 1000; the menu also offers 30, 60, 120, 144, 165, 240, 360 and 500 fps presets. Decade defaults still top out at 120; higher caps require a choice. Actual presented FPS depends on monitor refresh and rendering speed. |
| C or P | Cycle forward through eight palette families. Shift reverses direction. Ctrl+Alt saves one favorite palette for future launches. Alt recalls it. |
| Pause/Break | Pause or resume palette animation and automatic pattern advance. Space can still request a transition. |
| Scroll Lock | Turning Scroll Lock on during the session holds the current pattern. If it was already on at startup, turn it off and back on to activate the hold. Palette cycling continues. |
| K / L | Select a new palette / lock or unlock automatic pattern changes. |
| Right / Left | Make palette cycling faster / slower. Each press changes the step interval by 5 ms, within 5–1000 ms. |
| Numpad 5, =, Ctrl+F1, Alt+F1, Ctrl+Alt+F1 | Reset palette speed to the DOS 4.10 interval, approximately 54.9255 ms. The keypad shortcut works with Num Lock on or off. |
| Up / Down | Hold each pattern longer / advance sooner. Each press changes the hold by 5 seconds, within 5–300 seconds. The initial hold is 20 seconds. |
| Escape / Q | Return from fullscreen to the window / quit. |

Control changes briefly appear in the upper-left corner. A nits change shows the selected target and that monitor's Windows-reported maximum; SDR views are labeled SDR. This is display metadata, not a measured brightness guarantee. F4 keeps the preset, render resolution, pattern/palette, HDR path, swap-chain bit depth and nits target visible in a two-line banner. The F1/? keyboard summary uses separate, aligned key and explanation columns, section colors, and a darkened background.

At the original center and size, classic uses the exact upstream integer patterns on a 320×200 field with discrete palette indices. If the center or size is changed, it evaluates the upstream floating formulas within that same 320×200 field and keeps discrete indices. The full field is enlarged across the output, including while a later decade's higher-detail field is being prepared. The original DOS 4.10 palette interval is approximately 54.9255 ms. A classic launch opens with the original bitmap. Palette cycling uses the upstream palette functions; automatic and requested pattern transitions use the configured elapsed-time fade or crossfade. Modern evaluates the upstream formulas on a worker thread and retains both the legacy byte indices and a fractional 32-bit phase field. Enhanced mode interpolates the palette in linear light with a smooth cubic curve, expands the color volume using Display P3 primaries and maps highlights from the selected target into the display-reported peak with a smooth shoulder and uniform color scaling. While the field is being prepared the scene uses its classic index map. Both eras share the scene clock and pattern selection.

Fullscreen uses physical monitor coordinates with per-monitor DPI awareness. Each window is backed by its own DXGI flip-model swap chain. The app uses the existing desktop display mode. The 2030s renderer prefers an FP16 linear scRGB swap chain. Colors above SDR white and outside the sRGB gamut survive composition on an HDR output. Windows manages the final connector signal. A PQ/BT.2020 10-bit path remains available if scRGB negotiation fails. The renderer reads each monitor's Windows SDR white level for UI/reference white and uses the selected nits target for highlights. Output color-space and luminance changes are polled so the views can be rebuilt when needed.

Wallpaper creates a view behind the icons on each monitor. The Multi-monitor menu chooses independent warps, the same warp repeated on all screens, or one warp spanning the virtual desktop. Shared modes use one Scene object and advance its clock once per update. Spanning mode maps each monitor to its portion of the shared canvas, including negative monitor coordinates. The checkbox **Use this layout on all monitors in fullscreen** controls fullscreen coverage explicitly. With it off, fullscreen stays on the current monitor. Wallpaper uses all monitors regardless of that checkbox. A normal window continues to show one view. Era, palette speed, duration, pause and manual advance controls apply across the wallpaper views. The focused window’s Alt+D shortcut leaves Alt+D available to other applications while wallpaper is running. Each view defaults to at most 120 frames per second in 2030s mode. The frame cap can be raised by explicit key or menu selection; presentation remains limited by monitor refresh and rendering throughput. Explorer's desktop host is version-dependent. The app listens for a recreated taskbar and lost wallpaper windows and rebuilds the views. The tray menu and command line remain available when the art has no keyboard focus.

Wallpaper tray actions apply to every monitor. Save favorite captures the first wallpaper view’s palette and Recall applies it to all views. Each FPS counter measures its own output.

The Display submenu includes per-monitor output information and a smooth gradient test. --status includes the selected HDR target, Windows reference white, reported and mapped peaks, field size, swap-chain precision and current output mode. Use Faster, Slower, Reset speed, Hold longer or Advance sooner to change them in any presentation mode. Palette speed changes apply to the current session. Select Speed and frame rate → Save current palette speed as default in the surface or tray menu to save that value. Pattern duration also requires an explicit save under Pattern and palette. Layout and scale save automatically. For a spanning warp, center changes require **Warp center and size → Save spanning center for this monitor arrangement**. Space, automatic advance and Backspace use the transition settings described above.

## Animation timing and monitor layouts

The animation clock is independent of the presentation frame cap. DOS Acid Warp 4.10 uses the PC timer at 1193180 / 65536, approximately 18.2065 palette updates per second. The supplied SDL port uses 30 ms, approximately 33.3 updates per second. This edition now defaults to the DOS interval in every decade. Modern rendering interpolates between palette states at the available refresh rate. Frame-cap changes alter smoothness while elapsed animation time determines palette progression.

Ctrl+Alt+S and the right-click/tray Multi-monitor submenu offer Different, Same and Span. The submenu is disabled with one monitor. Different keeps independent scene sequences. Same shares the pattern, seed, palette and clock. Span shares that scene and one virtual-desktop canvas. Physical HDR/SDR color appearance can still differ between monitors.

Ctrl+Alt+arrows moves the center in increments of 2.5% of the canvas. Ctrl+Alt+plus/minus changes scale by a factor of 1.1. Both key sets work. Ctrl+Alt+Home or Ctrl+Alt+keypad 5 restores center 0.5, 0.5 and scale 1. Modern modes reevaluate the procedural field for the new coordinates. Classic mode scales and positions its finite 320×200 raster, so shrinking it can reveal margins.

Ctrl+Alt+Numpad Plus now controls warp size. Use Ctrl+Alt+T for the original/enhanced color comparison.

## Options file

The human-readable AcidWarp2030.ini sits beside the active EXE. It stores [Display], [Animation], [MultiMonitor], [Warp], and monitor-specific [WarpSpan.*] sections. Existing registry defaults are read for migration when an INI value is absent. Saved defaults and geometry changes write the INI, preserving other keys and comments. Verified replacement backups are kept in backups/. Edit the INI while AcidWarp is stopped. The existing favorite palette is still stored in the registry.

Layout and scale are saved after each adjustment. Spanning center adjustments remain temporary until the save command is selected. Centers outside the spanning layout still save automatically. Arrow keys and palette speed resets leave the saved speed alone. Saving palette speed requires selecting the menu command. [MultiMonitor] Fullscreen controls whether the selected layout applies to fullscreen as well as wallpaper. [Warp] uses normalized canvas center coordinates and a scale multiplier for non-spanning views. Each spanning monitor arrangement gets a [WarpSpan.<identifier>] section, keyed by connected monitor identities, positions and resolutions. That section is shared between fullscreen and wallpaper for a matching arrangement. A different monitor count or arrangement selects its own center, initially 0.5, 0.5. The current installation's saved peak is 1500 nits; use --set-default-nits to choose a different startup value.

Saved behavior is explicit:

| Setting | Persistence |
|---|---|
| Era, presentation and nits changes during a session | Temporary; their --set-default-* CLI options save startup defaults |
| Experimental vivid grayscale treatment | Temporary, off at every launch; V or the Pattern and palette menu toggles it |
| Palette speed / pattern hold | Temporary until the corresponding save command; transition Settings also has Save defaults |
| Fade / experimental crossfade | Apply this run is temporary; Save defaults writes the INI |
| Layout, fullscreen-all-monitors checkbox and warp scale | Saved automatically in the INI |
| Non-spanning warp center | Saved automatically |
| Spanning warp center | Saved only by its menu command, separately per monitor arrangement |
| Favorite palette | Saved explicitly by Ctrl+Alt+C/P or the favorite menu command, in the registry |
| Pattern history, pause, locks, FPS cap/overlays and comparison state | Temporary |

## HDR brightness

`--nits 3000` sets the active session's HDR peak. When sent to a running graphical copy, it also shows per-monitor target and reported-maximum feedback. `--set-default-nits 3000` saves the default for future launches. Accepted values are 80–10000 nits. The built-in fallback is 3000 nits; your INI currently specifies 1500 nits. This is a requested rendering target. When it exceeds Windows' reported display peak, enhanced HDR applies a smooth highlight shoulder into that reported range and --status shows mapped_peak. The actual display luminance depends on the monitor and signal path. See docs/HDR-COLOR-RESEARCH.md for the mapping and its limits.

Right-click the visualizer or open its tray menu to choose Display → Enhanced color, Original / Enhanced comparison, or Smooth gradient test. The comparison uses one output signal and shows the two color pipelines at the same animation time. Drag the divider horizontally. The Display menu offers a separate simulation of 8-bit PQ quantization within the same HDR signal. HDR10+ metadata is not generated. FP16 describes the application's swap chain; the physical HDMI/DisplayPort depth remains controlled by Windows and the driver.

## Command line

Run these examples from the project root in PowerShell.

~~~powershell
.\AcidWarp2030.exe --mode 1990s --windowed
.\AcidWarp2030.exe --mode 2030s --switch-to-fullscreen
.\AcidWarp2030.exe --wallpaper
.\AcidWarp2030.exe --next
.\AcidWarp2030.exe --pause
.\AcidWarp2030.exe --resume
.\AcidWarp2030.exe --status | Out-String
.\AcidWarp2030.exe --set-default-mode 2030s --set-default-fullscreen on
.\AcidWarp2030.exe --quit
~~~

Use --help, --?, help or ? for the command-line reference. Interactive help uses the whole current console for a continuously moving abstract intro with large diagonal ACIDWARP lettering until a key is delivered to the console. A separate keypress dismisses the help. Modifier keys and Alt+PrintScreen do not advance either screen. On sufficiently large consoles the help title is rendered as seven-row block lettering that moves one character at a time; its accent blinks while section headings use different colors. On small consoles it uses a compact title. The travel is approximately five seconds each way. Heading colors cycle; Up/Down/PageUp/PageDown scroll the help. Any other key returns to the original console screen. The shell waits throughout, so its next prompt appears after help closes. Redirected output is plain and returns immediately. --fullscreen and --switch-to-fullscreen both set fullscreen. Repeating either preserves fullscreen. --mode accepts 1990s, 2000s, 2010s, 2020s or 2030s. --set-default-fullscreen accepts on or off. Runtime switches control the primary process or initialize it if needed. A defaults-only command saves preferences without opening a window. Defaults are stored in the EXE's INI sidecar. Existing HKCU\Software\ClaireCJS\AcidWarp2030 values are used for migration. Explicit startup values take precedence over saved defaults. When a command includes multiple presentation or era flags, the last in each group wins.

--status queries the running instance and exits. If AcidWarp is stopped, it prints Stopped without launching the visualizer. The executable now uses a console entry point, so command shells wait for help and status commands. Normal visualizer launches start a background worker and return after it is ready. The PowerShell pipeline shown above is optional. --status reports the active era, presentation, pattern, transition, monitor geometry, output color path, requested and mapped HDR peaks, target refresh and recent DXGI presentation statistics. Allow a few seconds after switching views for a measurement. “Unavailable” means DXGI has not supplied a usable interval. An HDR10 status confirms the application's negotiated swap chain. Physical display calibration is a separate measurement.

## Build

Install Visual Studio 2022 Community or Build Tools with **Desktop development with C++**, the x64 MSVC tools and a Windows 10/11 SDK. Double-click build\tools\Build.bat, or run it from a Command Prompt. Close the active program before replacing its executable.

~~~bat
cd /d C:\util2\AcidWarp2030
build\tools\Build.bat
~~~

The builder locates the compiler with vswhere, compiles the retained C pattern and palette modules and the C++ Windows host, embeds version information and links the self-contained x64 executable with a console entry point and a background graphical worker. Each run uses a fresh build directory. Maintained build and maintenance scripts live in build/tools/; the other build subfolders hold generated output. The builder verifies a replacement backup and the installed binary. The build uses local compiler and SDK files.

For HDR verification, run build\tools\BuildHdrTest.bat. The GPU readback test verifies continuous phases, FP16 precision, split equivalence, divider position, brightness, and linear FP16/PQ crossfades. Run build\tools\BuildTimingTest.bat for frame-rate-independent palette timing, fixed/random/zero fades and exact history restoration. Run python -B tests\tray_ansi.py to check the tray command's Windows Terminal arguments and maximized/fullscreen console fallback; it builds a temporary wt.exe stand-in with build\tools\BuildWtStub.bat. With the graphical program closed, python -B tests\transitions.py tests the Settings dialog, validation, session-only apply, explicit persistence and Backspace in an isolated tests/runs copy. python -B tests\ansi_warp.py and python -B tests\console_help.py use hidden disposable consoles. Reports belong in tests/reports. The older smoke.py and hdr_integration.py scripts remain development probes: they include historical assumptions about default nits, saved settings and capture filenames and should be reviewed before running on a customized installation. build\tools\BuildCapture.bat builds their window-capture helper.

## Folder organization

The project follows the source/build-tools/docs/release separation in PAFPlayer's AGENTS.md, adapted to this native executable.

| Location | Contents |
|---|---|
| Project root | Active AcidWarp2030.exe, its live INI sidecar, synchronized full README.md, AGENTS.md, requested TODO.txt, and Git metadata |
| src/ | Native application sources; src/upstream retains the AcidWarp pattern/palette source and original notices |
| build/tools/ | Application installer/builder and test-probe builders |
| docs/ | Full manual, changelog, instructions and research notes |
| releases/ | Immutable versioned runnable snapshots and their release notes |
| archive/ | Preserved older implementations and their dependencies: sdl-baseline/ and dos-4.10/ |
| build/ | Generated compiler output and test-probe executables, each build in a fresh directory |
| tests/ | Test sources and runners |
| tests/reports/ | Test logs, captures and diagnostics |
| tests/runs/ | Isolated executable/INI copies used by integration tests |
| backups/ | Verified replacement backups, preserved rather than deleted |

The comparison survey is in docs/COMPARISON-RESEARCH.md and the HDR investigation is in docs/HDR-COLOR-RESEARCH.md. The legacy SDL binary and SDL SDK stay together in archive/sdl-baseline; the current executable uses the native Direct3D path and does not need that SDL DLL. The original DOS source/binary archive is kept in archive/dos-4.10. Build notes in docs/references/SDL-BASELINE.md and timing evidence in docs/references/DOS-TIMING.md document those implementations. Preserve the root INI when updating the executable.

## Credits and development references

Acid Warp was written by Noah Spurrier and Mark Bilk. Steven Wills made the Linux port and Boris Gjenero created the SDL port. The retained source is based on dreamlayers/acidwarp at cf5e52ff7793df1cb2dffaf693b672b66cca3049. Original notices and documentation are in src/upstream. The old Windows SDL port supplied a classic visual/control reference. Its 30 ms palette cadence differs from the verified DOS interval, which this edition uses by default. The new Windows presentation layer supplies DXGI fullscreen, per-display rendering and application control.

[Upstream AcidWarp](https://github.com/dreamlayers/acidwarp) · [Windows Advanced Color](https://learn.microsoft.com/en-us/windows/win32/direct3darticles/high-dynamic-range) · [Explorer desktop host discussion](https://github.com/lively-community/lively/issues/2074)
