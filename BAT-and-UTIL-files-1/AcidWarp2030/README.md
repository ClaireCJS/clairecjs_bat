# AcidWarp 2030

**AcidWarp 2030** is a Windows visualizer that animates the original Acid Warp patterns by cycling their colors. Run it in a window, fullscreen, as animated wallpaper across multiple monitors, or in a terminal with **ANSIWarp**.

Noah Spurrier and Mark Bilk wrote the original DOS Acid Warp. Steven Wills ported it to Linux, and Boris Gjenero made the SDL port. This edition carries those pattern and palette routines into a native Direct3D 11 application, with the original DOS palette cadence and modern display options. [Upstream AcidWarp](https://github.com/dreamlayers/acidwarp)

**Decades Mode** lets you choose between the chunky, indexed look of DOS Acid Warp and higher-resolution rendering with smoother color animation. Modern graphical modes extend the original palette into **true color**. The 2020s preset requests **10-bit SDR**, and the 2030s preset can use **floating-point HDR**. ANSIWarp can draw in **24-bit RGB** on compatible terminals.

[Download and run](#download-and-run) · [Decades Mode](#decades-mode) · [Command line](#command-line) · [Keyboard and menus](#keyboard-and-menus) · [ANSIWarp](#ansi-terminal-mode-aka-ansiwarp) · [Build from source](#build)

![AcidWarp visualizer HDR test capture with highlights mapped for preview](/tests/reports/hdr-tonemapped-1.6.0.png)

## Download and run

**To run it**, get `AcidWarp2030.exe` from the AcidWarp2030 project's GitHub **Releases** page if a Windows executable is attached, or use the minimal Git checkout below. Launch the executable on **64-bit Windows 10 or 11** with a Direct3D 11 capable graphics adapter. The app uses Windows DirectX libraries and needs no separate SDL installation. Keep `AcidWarp2030.ini` beside the executable if supplied. When replacing an older executable, keep your existing INI to retain your preferences.

### Minimal Git download

Copy the HTTPS URL from **Code → HTTPS** on the GitHub repository that contains AcidWarp2030. Set `$repo` to that URL in PowerShell. The historical `dreamlayers/acidwarp` repository is the SDL upstream.

~~~powershell
$repo = 'PASTE-ACIDWARP2030-HTTPS-CLONE-URL-HERE'
git clone --depth 1 --single-branch --filter=blob:none --no-checkout $repo AcidWarp2030-minimal
Set-Location AcidWarp2030-minimal
@('/AcidWarp2030.exe', '/AcidWarp2030.ini', '/README.md') | git sparse-checkout set --no-cone --stdin
git checkout
.\AcidWarp2030.exe
~~~

This requires a recent Git and a server that supports partial clones. It takes one revision of the default branch and fetches file contents for the three selected paths. The executable must be tracked on that branch. If it is distributed only as a GitHub release asset, get it from **Releases**. Git does not fetch release attachments with a clone.

### Full Git download

Use the same HTTPS URL to get the full tracked tree and Git history. This is the option for source, maintained builders, tests, and any archives committed to the repository.

~~~powershell
$repo = 'PASTE-ACIDWARP2030-HTTPS-CLONE-URL-HERE'
git clone $repo AcidWarp2030
Set-Location AcidWarp2030
~~~

GitHub's **Code → Download ZIP** gives you the selected branch's tracked files as a snapshot. A full clone also includes Git history. Ignored local build output is outside both downloads unless it was explicitly tracked.

## Decades Mode

The *pattern field* controls detail. Fullscreen scales the field to fit the display without changing the desktop resolution. The frame caps below are defaults, and actual FPS depends on your display and hardware.

| Decade | Pattern field | Default cap | Color and output |
|---|---:|---:|---|
| **1990s** | 320 × 200 | 30 FPS | Discrete palette indices for the original DOS look |
| **2000s** | 1024 × 760 | 30 FPS | Interpolated true color in SDR |
| **2010s** | 1280 × 720 | 60 FPS | Interpolated true color in SDR |
| **2020s** | 1920 × 1080 | 60 FPS | Requests 10-bit SDR |
| **2030s** | 4K+ | 120 FPS | Prefers FP16 scRGB HDR, with 10-bit PQ as an HDR fallback and SDR for SDR displays |

Use **Decades Mode** in the menu or see the [keyboard shortcuts](#keyboard-and-menus). The 1990s preset stretches its original field to fit widescreen output.

## First launch

Open the tray icon with either mouse button. The table under **Keyboard and menus** lists shortcuts for changing decades, advancing patterns, pausing, switching presentation, and quitting.

**Start with Windows** is an opt-in checkbox in the tray or surface Settings menu. It registers this executable for the current Windows account under `HKCU\Software\Microsoft\Windows\CurrentVersion\Run` as `Claire.AcidWarp2030`; it does not require administrator rights. At sign-in it uses the saved decade and fullscreen defaults. Unchecking removes only this AcidWarp startup entry. If you move the executable, switch the option off and on again to store its new path. Windows may delay startup, and Task Manager's Startup Apps setting can separately disable a registered entry.

## Command line

Run these examples from the project root in PowerShell.

~~~powershell
.\AcidWarp2030.exe --mode 1990s --windowed
.\AcidWarp2030.exe --mode 2030s --switch-to-fullscreen
.\AcidWarp2030.exe --wallpaper
.\AcidWarp2030.exe --ansi
.\AcidWarp2030.exe --next
.\AcidWarp2030.exe --pause
.\AcidWarp2030.exe --resume
.\AcidWarp2030.exe --status | Out-String
.\AcidWarp2030.exe --set-default-mode 2030s --set-default-fullscreen on
.\AcidWarp2030.exe --quit
~~~

Use `--help` for the complete option list. Interactive help opens in the current console. Redirected help prints plain text and exits.

| Help shortcut | Action |
|---|---|
| Up / Down / Page Up / Page Down | Scroll the help |

`--fullscreen` and `--switch-to-fullscreen` both set fullscreen. Repeating either preserves fullscreen. --mode accepts 1990s, 2000s, 2010s, 2020s or 2030s. --set-default-fullscreen accepts on or off. Runtime switches control the primary process or initialize it if needed. A defaults-only command saves preferences without opening a window. Defaults are stored in the EXE's INI sidecar. Existing HKCU\Software\ClaireCJS\AcidWarp2030 values are used for migration. Explicit startup values take precedence over saved defaults. When a command includes multiple presentation or era flags, the last in each group wins.

--status queries the running instance and exits. If AcidWarp is stopped, it prints Stopped without launching the visualizer. The executable now uses a console entry point, so command shells wait for help and status commands. Normal visualizer launches start a background worker and return after it is ready. The PowerShell pipeline shown above is optional. --status reports the active era, presentation, pattern, transition, monitor geometry, output color path, requested and mapped HDR peaks, target refresh and recent DXGI presentation statistics. Allow a few seconds after switching views for a measurement. “Unavailable” means DXGI has not supplied a usable interval. An HDR10 status confirms the application's negotiated swap chain. Physical display calibration is a separate measurement.

## Keyboard and menus

The same actions are available through the tray or visualizer menu where indicated. Keyboard shortcuts apply while the visualizer has focus.

| Shortcut | Effect and menu equivalent |
|---|---|
| Alt+O | Cycle all five presets. See [Alt+O decade presets](#alto-decade-presets) below. |
| NumPad Plus | Toggle **Display → Enhanced color**. |
| V | Toggle an experimental vivid tint for the original grayscale palette families in modern decades. Off by default; 1990s mode and the original half of comparison remain unchanged. |
| Ctrl+Alt+S | Open **Multi-monitor**. |
| Ctrl+Alt+Arrows | Move the warp center. Normal arrows and keypad 4/6/8/2 work. |
| Ctrl+Alt+Plus / Minus | Grow / shrink the warp. Main keyboard and keypad work. |
| Ctrl+Alt+Home / Ctrl+Alt+Numpad 5 | Restore the original center and scale. |
| Ctrl+T / Ctrl+Alt+T | Toggle high-precision output / compare original with enhanced rendering. |
| O | Change era in the current scene. A brief overlay names the selected era. |
| Alt+N / Ctrl+Alt+N | Cycle session HDR peak target: 1500/3000 nits or 600/1500/3000 nits respectively. Each monitor briefly shows its own Windows-reported maximum. Does not save a default. |
| Space or N | Choose **Next pattern** using the configured fade or experimental crossfade. The default fade is three seconds total. Holding Space requests one change. |
| Backspace | Return through up to 64 previously visited patterns, restoring their seed and saved palette state. History is kept for this run only. |
| Alt+Enter | Enter borderless fullscreen on the window's monitor, or restore its previous window placement. |
| Alt+D | With the visualizer focused, give every monitor its own wallpaper. Choose **Return to windowed** in the tray menu to restore the original window, or use --windowed. |
| ? / F1 | Toggle the on-screen keyboard summary. Modified F1 speed resets remain available. |
| F4 | Toggle a two-line display banner showing decade preset, render resolution (4K/1080p/720p where applicable), pattern, palette, HDR/SDR mode, swap-chain bits per color channel and nits target. Cable bit depth is controlled by Windows and the driver. |
| F5 | Toggle measured presentation FPS in the upper right. |
| [ / ] | Lower / raise the frame cap by 10 fps, from 10 to 1000; the menu also offers 30, 60, 120, 144, 165, 240, 360 and 500 fps presets. Decade defaults still top out at 120; higher caps require a choice. Actual presented FPS depends on monitor refresh and rendering speed. |
| C or P | Cycle forward through eight palette families. Shift reverses direction. Ctrl+Alt saves one favorite palette for future launches. Alt recalls it. |
| Pause/Break | Toggle **Pause** for palette animation and automatic advance. Manual advance remains available. |
| Scroll Lock | Turning Scroll Lock on during the session holds the current pattern. If it was already on at startup, turn it off and back on to activate the hold. Palette cycling continues. |
| K / L | Select a new palette / lock or unlock automatic pattern changes. |
| Right / Left | Make palette cycling faster / slower. Each press changes the step interval by 5 ms, within 5–1000 ms. |
| Numpad 5, =, Ctrl+F1, Alt+F1, Ctrl+Alt+F1 | Reset palette speed to the DOS 4.10 interval, approximately 54.9255 ms. The keypad shortcut works with Num Lock on or off. |
| Up / Down | Hold each pattern longer / advance sooner. Each press changes the hold by 5 seconds, within 5–300 seconds. The initial hold is 20 seconds. |
| Escape / Q | Return from fullscreen to the window / quit. |

### Alt+O decade presets

| Decade | Pattern field | Default cap | Color and output |
|---|---:|---:|---|
| **1990s** | 320 × 200 | 30 FPS | Discrete palette indices for the original DOS look |
| **2000s** | 1024 × 760 | 30 FPS | Interpolated true color in SDR |
| **2010s** | 1280 × 720 | 60 FPS | Interpolated true color in SDR |
| **2020s** | 1920 × 1080 | 60 FPS | Requests 10-bit SDR |
| **2030s** | 4K+ | 120 FPS | Prefers FP16 scRGB HDR, with 10-bit PQ as an HDR fallback and SDR for SDR displays |

## ANSI Terminal Mode aka ANSIWarp

Run `AcidWarp2030.exe --ansi` from a terminal, or select **Launch ANSiWarp** from the tray or visualizer menu. The menu opens Windows Terminal fullscreen when available. Otherwise, AcidWarp opens a separate console and requests fullscreen.

ANSIWarp runs independently of the graphical visualizer and can run beside it. Use `--mode 1990s` (or another decade) to choose the initial era. Terminal mode uses SDR, draws two vertical samples per character cell, and uses **24-bit RGB** on compatible terminals. Older consoles fall back to 16 colors. Resize the terminal to change the amount of detail. Terminal sessions do not save settings.

| Shortcut | Action |
|---|---|
| O / Alt+O | Switch between the 1990s and 2030s or cycle all five decades, respectively |
| Space / N, Backspace | Advance or return to the previous pattern, respectively |
| C / P, Shift+C / Shift+P, K | Cycle palettes forward or backward, or pick a random palette |
| Alt+C / Alt+P | Recall the graphical app's saved favorite palette |
| Left / Right, Up / Down | Adjust palette speed or pattern duration, respectively |
| = / NumPad 5 / modified F1 | Reset palette speed |
| Pause, L / Scroll Lock | Pause animation or hold patterns, respectively |
| Ctrl+Alt+Arrows, Ctrl+Alt+Plus / Minus, Ctrl+Alt+Home | Move, resize or reset the warp, respectively |
| NumPad Plus, Ctrl+Alt+T | Toggle enhanced color or compare both pipelines, respectively |
| F4 / F5, [ / ] | Show pattern information or measured FPS, or adjust the frame cap |
| ? / F1 | Show the keyboard reference |
| Q | Prompt to quit. Confirm with Y or Enter, or cancel with N or Escape |
| Ctrl+C / Ctrl+Break | Quit immediately and restore the previous console screen |

The terminal host may reserve some keys or mouse gestures. Use the host's fullscreen command when needed.

### Terminal captures

Sizes are in columns × rows. These PNGs show 2030s mode at five terminal sizes. The three larger images are rendered from complete ANSI frames recorded directly from AcidWarp at those grid sizes.

#### 80 × 25 characters

![ANSIWarp in a 80 × 25 character terminal](/docs/ansiwarp-80x25.png)

#### 160 × 50 characters

![ANSIWarp in a 160 × 50 character terminal](/docs/ansiwarp-160x50.png)

#### 320 × 100 characters

![ANSIWarp in a 320 × 100 character terminal](/docs/ansiwarp-320x100.png)

#### 640 × 200 characters

![ANSIWarp in a 640 × 200 character terminal](/docs/ansiwarp-640x200.png)

#### 1280 × 400 characters

![ANSIWarp in a 1280 × 400 character terminal](/docs/ansiwarp-1280x400.png)

## Pattern transition settings

Right-click the app surface or tray icon, then choose **Settings → Time between patterns and fading...**. There are three independent controls:

- **Time between patterns:** how long a pattern is held before automatic advance; default 20 seconds.
- **Fade length:** the full fade out through black and fade in, with the pattern changing at the midpoint; default 3 seconds. Zero changes immediately.
- **Crossfade (experimental):** default 0 (disabled). A value above zero replaces the fade through black with an overlapping image blend of that duration. The graphical renderer blends a frozen outgoing frame into the incoming animated pattern. Overlays in that outgoing frame may briefly blend too. It needs an additional frame-sized GPU texture per view. Recreating a display view during a crossfade can cut directly to the incoming image.

Enter a fixed number of seconds or a range such as `10-30`. The explanation updates immediately to **Random fade length between 10 and 30 seconds**. A fresh duration is sampled for each transition; range endpoints must be ordered. Pattern hold accepts 1–3600 seconds (rounded to whole seconds); fade and crossfade accept 0–3600 seconds, including decimals. **Apply this run** changes the current session; **Save defaults** applies and saves all three fields to `[Animation]` in the INI sidecar using `PatternHoldSeconds`, `FadeSeconds` and `CrossfadeSeconds`. Cancel leaves settings unchanged. In-progress transitions finish with the duration already chosen.

Backspace goes to the previous pattern, not a previous decade. It restores the original pattern seed and saved palette state, using the selected transition style. Each independent monitor has its own history. A transition already in progress must finish before another forward/back request is accepted. ANSiWarp supports Backspace and reads the same saved transition settings at launch; configure them from the graphical Settings menu or the INI sidecar.

## Animation timing and monitor layouts

The animation clock is independent of the presentation frame cap. DOS Acid Warp 4.10 uses the PC timer at 1193180 / 65536, approximately 18.2065 palette updates per second. The supplied SDL port uses 30 ms, approximately 33.3 updates per second. This edition now defaults to the DOS interval in every decade. Modern rendering interpolates between palette states at the available refresh rate. Frame-cap changes alter smoothness while elapsed animation time determines palette progression.

Ctrl+Alt+S and the right-click/tray Multi-monitor submenu offer Different, Same and Span. The submenu is disabled with one monitor. Different keeps independent scene sequences. Same shares the pattern, seed, palette and clock. Span shares that scene and one virtual-desktop canvas. Physical HDR/SDR color appearance can still differ between monitors.

Ctrl+Alt+arrows moves the center in increments of 2.5% of the canvas. Ctrl+Alt+plus/minus changes scale by a factor of 1.1. Both key sets work. Ctrl+Alt+Home or Ctrl+Alt+keypad 5 restores center 0.5, 0.5 and scale 1. Modern modes reevaluate the procedural field for the new coordinates. Classic mode scales and positions its finite 320×200 raster, so shrinking it can reveal margins.

Ctrl+Alt+Numpad Plus now controls warp size. Use Ctrl+Alt+T for the original/enhanced color comparison.

## HDR nits comparison

Choose **HDR nits comparison...** at the top level of the visualizer or tray right-click menu, or run `AcidWarp2030.exe --hdr-test`. A separate comparison window opens on the active HDR display with the highest reported peak. Press **Space** in that window to begin. It starts with a single frozen pattern at 600 nits.

| Key | Comparison control |
| --- | --- |
| S | Toggle single view and all three side-by-side columns; entering columns restores every target |
| 1 / 2 / 3 | In single view, select 600 / 1500 / 3000 nits. In columns, toggle the corresponding section |
| P / Shift+P / Backspace | Next / previous / previous frozen pattern, shared across all sections |
| C / Shift+C | Next / previous frozen palette, shared across all sections |
| G | Toggle the current frozen pattern and a grayscale ramp |
| Space | Show or hide the comparison key summary after starting |
| Q / Esc | Finish the test and choose a saved nits default |

Visible columns expand equally to fill the screen. One visible section stays fullscreen, and the final visible section stays enabled. The same frozen pattern and palette are used for all targets. The labels show the requested targets, while the HDR renderer maps them to the reported display capability. The comparison opens at its Space prompt on every launch. P cycles through all 40 patterns with a shared frozen palette and seed, and every visible section updates together. Shift+P and Backspace retrace the patterns visited during this test, using the same shared seed and frozen palette in every section. At the first pattern, either previous-pattern key keeps that pattern visible. P, Shift+P and Backspace during the ramp return to the pattern view. Pressing S to enter columns restores 600, 1500 and 3000 nits together, even if sections were previously hidden. C cycles forward through the eight palette families and Shift+C cycles backward. The selected palette stays frozen and shared across every visible section, including sections shown again after being hidden. Changing palettes during the grayscale ramp returns to the pattern view. Labels show the current pattern and palette numbers.

When you finish with Q, Esc, or the window close button, a smaller window shows the current saved default. Select 600, 1500, or 3000 nits with 1, 2, or 3, then press Enter to save it for future launches. Q or Esc closes that window while keeping the current default. The choice is saved as [Display] PeakNits in the executable's INI sidecar.

## HDR brightness

`--nits 3000` sets the active session's HDR peak. When sent to a running graphical copy, it also shows per-monitor target and reported-maximum feedback. `--set-default-nits 3000` saves the default for future launches. Accepted values are 80–10000 nits. The built-in fallback is 3000 nits; your INI currently specifies 1500 nits. This is a requested rendering target. Enhanced HDR rolls each color smoothly into the lower of the target and the available display peak. This preserves gradation in saturated highlights even when conversion to scRGB would raise a channel above the ceiling. Use --status to see mapped_peak. The actual display luminance depends on the monitor and signal path. See docs/HDR-COLOR-RESEARCH.md for the mapping and its limits.

Right-click the visualizer or open its tray menu to choose **Display → Enhanced color** (NumPad Plus), **Original / Enhanced comparison** (Ctrl+Alt+T), or **Smooth gradient test**. The comparison uses one output signal and shows the two color pipelines at the same animation time. Drag the divider horizontally. The Display menu offers a separate simulation of 8-bit PQ quantization within the same HDR signal. HDR10+ metadata is not generated. FP16 describes the application's swap chain; the physical HDMI/DisplayPort depth remains controlled by Windows and the driver.

![AcidWarp test capture showing on-screen nits feedback](/tests/reports/nits-feedback-1.13.0-final.png)

### Rendering details

At the original center and size, classic uses the exact upstream integer patterns on a 320×200 field with discrete palette indices. If the center or size is changed, it evaluates the upstream floating formulas within that same 320×200 field and keeps discrete indices. The full field is enlarged across the output, including while a later decade's higher-detail field is being prepared. The original DOS 4.10 palette interval is approximately 54.9255 ms. A classic launch opens with the original bitmap. Palette cycling uses the upstream palette functions; automatic and requested pattern transitions use the configured elapsed-time fade or crossfade. Modern evaluates the upstream formulas on a worker thread and retains both the legacy byte indices and a fractional 32-bit phase field. Enhanced mode interpolates the palette in linear light with a smooth cubic curve, expands the color volume using Display P3 primaries and maps highlights from the selected target into the display-reported peak with a smooth shoulder and uniform color scaling. While the field is being prepared the scene uses its classic index map. Both eras share the scene clock and pattern selection.

Fullscreen uses physical monitor coordinates with per-monitor DPI awareness. Each window is backed by its own DXGI flip-model swap chain. The app uses the existing desktop display mode. The 2030s renderer prefers an FP16 linear scRGB swap chain. Colors above SDR white and outside the sRGB gamut survive composition on an HDR output. Windows manages the final connector signal. A PQ/BT.2020 10-bit path remains available if scRGB negotiation fails. The renderer reads each monitor's Windows SDR white level for UI/reference white and uses the selected nits target for highlights. Output color-space and luminance changes are polled so the views can be rebuilt when needed.

Wallpaper creates a view behind the icons on each monitor. The Multi-monitor menu chooses independent warps, the same warp repeated on all screens, or one warp spanning the virtual desktop. Shared modes use one Scene object and advance its clock once per update. Spanning mode maps each monitor to its portion of the shared canvas, including negative monitor coordinates. The checkbox **Use this layout on all monitors in fullscreen** controls fullscreen coverage explicitly. With it off, fullscreen stays on the current monitor. Wallpaper uses all monitors regardless of that checkbox. A normal window continues to show one view. Era, palette speed, duration, pause and manual advance controls apply across the wallpaper views. The focused window’s Alt+D shortcut leaves Alt+D available to other applications while wallpaper is running. Each view defaults to at most 120 frames per second in 2030s mode. The frame cap can be raised by explicit key or menu selection; presentation remains limited by monitor refresh and rendering throughput. Explorer's desktop host is version-dependent. The app listens for a recreated taskbar and lost wallpaper windows and rebuilds the views. The tray menu and command line remain available when the art has no keyboard focus.

Wallpaper tray actions apply to every monitor. Save favorite captures the first wallpaper view’s palette and Recall applies it to all views. Each FPS counter measures its own output.

The Display submenu includes per-monitor output information and a smooth gradient test. --status includes the selected HDR target, Windows reference white, reported and mapped peaks, field size, swap-chain precision and current output mode. Use Faster, Slower, Reset speed, Hold longer or Advance sooner to change them in any presentation mode. Palette speed changes apply to the current session. Select Speed and frame rate → Save current palette speed as default in the surface or tray menu to save that value. Pattern duration also requires an explicit save under Pattern and palette. Layout and scale save automatically. For a spanning warp, center changes require **Warp center and size → Save spanning center for this monitor arrangement**. Space, automatic advance and Backspace use the transition settings described above.

## Options file

The human-readable AcidWarp2030.ini sits beside the active EXE. It stores [Display], [Animation], [MultiMonitor], [Warp], and monitor-specific [WarpSpan.*] sections. Existing registry defaults are read for migration when an INI value is absent. Saved defaults and geometry changes write the INI, preserving other keys and comments. Verified replacement backups are kept in backups/. Edit the INI while AcidWarp is stopped. The existing favorite palette is still stored in the registry. The optional Start with Windows registration is a separate per-user Run entry.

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
| Start with Windows | Opt-in per-user Windows Run registry entry; not stored in the INI |
| Pattern history, pause, locks, FPS cap/overlays and comparison state | Temporary |

## Build

Install Visual Studio 2022 Community or Build Tools with **Desktop development with C++**, the x64 MSVC tools and a Windows 10/11 SDK. Double-click build\tools\Build.bat, or run it from a Command Prompt. Close the active program before replacing its executable.

~~~bat
cd /d C:\util2\AcidWarp2030
build\tools\Build.bat
~~~

The builder locates the compiler with vswhere, compiles the retained C pattern and palette modules and the C++ Windows host, embeds version information and links the self-contained x64 executable with a console entry point and a background graphical worker. Each run uses a fresh build directory. Maintained build and maintenance scripts live in build/tools/; the other build subfolders hold generated output. The builder verifies a replacement backup and the installed binary. The build uses local compiler and SDK files.

For HDR verification, run build\tools\BuildHdrTest.bat. The GPU readback test verifies continuous phases, FP16 precision, split equivalence, divider position, seven HDR color ramps, and linear FP16/PQ crossfades. See docs/COMPARISON-RESEARCH.md for the pinned 320×200 comparison and tests/classic_fixture.py for its reproduction script. Run build\tools\BuildTimingTest.bat for frame-rate-independent palette timing, fixed/random/zero fades and exact history restoration. Run python -B tests\tray_ansi.py to check the tray command's Windows Terminal arguments and maximized/fullscreen console fallback; it builds a temporary wt.exe stand-in with build\tools\BuildWtStub.bat. Run python -B tests\startup_option.py to toggle and verify the per-user startup entry while restoring its original state afterward. With the graphical program closed, python -B tests\transitions.py tests the Settings dialog, validation, session-only apply, explicit persistence and Backspace in an isolated tests/runs copy. python -B tests\ansi_warp.py and python -B tests\console_help.py use hidden disposable consoles. Reports belong in tests/reports. The older smoke.py and hdr_integration.py scripts remain development probes: they include historical assumptions about default nits, saved settings and capture filenames and should be reviewed before running on a customized installation. build\tools\BuildCapture.bat builds their window-capture helper.

## Folder organization

| Location | Contents |
|---|---|
| Project root | Active AcidWarp2030.exe, its live INI sidecar, AGENTS.md, requested TODO.txt, and Git metadata |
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

The comparison survey is in [docs/COMPARISON-RESEARCH.md](/docs/COMPARISON-RESEARCH.md) and the HDR investigation is in docs/HDR-COLOR-RESEARCH.md. The legacy SDL binary and SDL SDK stay together in archive/sdl-baseline; the current executable uses the native Direct3D path and does not need that SDL DLL. The original DOS source/binary archive is kept in archive/dos-4.10. Build notes in docs/references/SDL-BASELINE.md and timing evidence in docs/references/DOS-TIMING.md document those implementations. Preserve the root INI when updating the executable.

## Credits and development references

Acid Warp was written by Noah Spurrier and Mark Bilk. Steven Wills made the Linux port and Boris Gjenero created the SDL port. The retained source is based on dreamlayers/acidwarp at cf5e52ff7793df1cb2dffaf693b672b66cca3049. Original notices and documentation are in src/upstream. The old Windows SDL port supplied a classic visual/control reference. Its 30 ms palette cadence differs from the verified DOS interval, which this edition uses by default. The new Windows presentation layer supplies DXGI fullscreen, per-display rendering and application control.

[Upstream AcidWarp](https://github.com/dreamlayers/acidwarp) · [Windows Advanced Color](https://learn.microsoft.com/en-us/windows/win32/direct3darticles/high-dynamic-range) · [Explorer desktop host discussion](https://github.com/lively-community/lively/issues/2074)
