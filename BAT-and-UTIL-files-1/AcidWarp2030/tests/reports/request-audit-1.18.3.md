# AcidWarp2030 request audit — version 1.18.3

Scope: reviewed the requests visible in this conversation against current source, README, release notes and retained test reports. This is a source/evidence audit, not a fresh run of every historical integration test. No application behavior or saved preferences changed. Historical tests establish past results, not blanket proof against current regressions.

## Findings beyond TODO.txt

| Finding | Classification | Evidence and practical effect |
| --- | --- | --- |
| HDR10+ dynamic metadata is absent | Unimplemented part of the HDR10+ request | README and status explicitly disclose this. The renderer implements FP16 scRGB HDR with a 10-bit PQ fallback. Researching HDR10+ was completed; implementing it was not. |
| Physical 10-bit HDMI output is not verified by the application | Verification boundary | F4/status show swap-chain format. They do not query or establish actual connector bits per channel or TV processing. FP16 is 16-bit floating-point rendering, not confirmation of a 10-bit cable signal. |
| Ctrl+T changes HDR as well as precision in 2030s mode | Partial match to a precision-only A/B request | render.cpp attempts FP16/PQ only with tenBit enabled; disabling it selects an 8-bit SDR swap chain. This comparison changes more than quantization. The menu's separate simulated 8-bit/high-precision split keeps one HDR signal and better isolates precision. Ctrl+Alt+T now compares original/enhanced rendering following the later request. |
| Favorite palette persists in registry | Partial compliance with sidecar-INI request | app.cpp SaveFavorite/Favorite and ANSIWarp use FavoritePalette under HKCU. README admits the exception. Animation/display/layout settings use INI. Windows sign-in registration appropriately uses the Windows Run registry key. |
| ANSiWarp frame cap stops at 120 | Parity gap | ansi_warp.inl RaiseCap uses min(120,...), whereas the graphical action supports up to 1000 and menu presets above 120. The later request for greater-than-120 choices was applied only to graphical rendering. |
| Some requested console help styling is absent | Partial cosmetic implementation | console_help.cpp supplies colors, symbols, blinking text, a large bitmap-style title, moving abstract field and diagonal text. It uses console character attributes rather than italic help text or true double-height terminal sequences. Large block lettering approximates the size request. No call/import to copy-move-post.py or the shared Python color-cycling utility is used; colors cycle through a local fixed palette. ANSiWarp separately emits italic ANSI for ANSI. |
| Real Explorer restart not demonstrated | Verification gap | smoke.py posts TaskbarCreated; wallpaper_recovery.py closes an owned wallpaper child. Reports confirm those recovery paths, not an actual Explorer process restart. Do not call this full Explorer-restart verification. |
| No comprehensive current-version regression pass | Verification gap | Many tests/reports are from 1.0–1.16. Latest 1.18.3 HDR comparison test passed, but does not retest every earlier feature. Mixed-monitor wallpaper HDR/120 FPS has historical live evidence. |
| Classic is a DOS-inspired recreation, not exact older SDL behavior | Intentional approximation requiring honest disclosure | COMPARISON-RESEARCH.md pins source, indices, palettes and controls. Default geometry/timing follow DOS at 18.2065 Hz; the older Windows SDL uses about 33.3 Hz, different center/color parameters and fade behavior. Current default is a configurable 3-second black fade; DOS also had white fades. User later explicitly accepted the 18.2 Hz starting rate, so that timing difference is not an unfinished fix. |

TODO.txt's physical-instrument blocker remains valid. Requested 3000-nit rendering is also mapped against the Windows-reported maximum; selecting 3000 is not proof that the panel emits 3000 nits. This limit is disclosed in the manual and renderer.

## Request coverage

Implemented means located in current source; named reports are retained evidence. It does not imply every item was retested during this audit.

| Request group | Current coverage / evidence |
| --- | --- |
| Project path; deprecated folder rename | Project exists at C:\util2\AcidWarp2030; C:\new\AcidWarp (SDLAcidWarp).deprecated-by-better-sdl-port exists. |
| Boris baseline; reuse patterns and palettes | src/upstream retains dreamlayers code and notices; README pins upstream revision. Native D3D host intentionally replaces SDL presentation. |
| Build BAT; organized root; AGENTS | build/tools/Build.bat, archives/build/docs/tests/releases/backups layout and instruction snapshot present. Root exceptions include user-requested TODO and INI. Layout audit passed. |
| Native fullscreen, original-size field upscaled | Per-monitor DPI-aware borderless fullscreen; classic field 320x200, later decade fields, full output sampling. Earlier clipping fixed; prior live/report evidence retained. Native desktop resolution is not changed. |
| Five eras and their default caps/color | 320x200/30; 1024x760/30; 720p/60; 1080p/60; current resolution/120. Classic indices; SDR true color; 10-bit SDR request; modern HDR preference with fallbacks. |
| O / Alt+O; retain scene/presentation; feedback | Endpoint switch / cycle five decades; setDecade retains pattern/seed/palette, resets decade frame cap and rebuilds output. Exact endpoint behavior messages exist. |
| Space fade and Backspace history | Scene history and elapsed-time transitions; default 3 seconds, fixed/range fade/crossfade settings and explicit save. Tests include timing/history and settings dialog. |
| App/tray taxonomy and controls | Same menu() implementation used by both; decades, presentation, speed/caps, palettes, geometry, settings, overlays, ANSI/HDR launch, pause and quit. |
| Single main graphical instance and CLI | Session-local mutex plus controller messages, startup serialization, live commands, defaults-only operation, precedence, status/help aliases and invalid-option help. Historical race/status tests exist. ANSiWarp and HDR test intentionally run independently. |
| Status does not start visualizer or hold shell | Console entry point; stopped query returns Stopped; live query has bounded messaging. README documents status. |
| Left/right speed; reset variants; up/down duration | Implemented with upper-left action feedback. Palette clock separate from frame cap. Default DOS 18.2065 updates/sec verified at 30/60/120/144 in timing report. |
| C/P aliases, shift reverse, favorite save/recall | Implemented in graphical and ANSI controls; registry storage exception above. |
| Scroll Lock startup exception | Session hold logic ignores an already-enabled startup state until toggled. Palette continues. |
| F1/?; F4 details; F5 upper-right FPS | Graphical help has right-aligned key and left-aligned meaning columns, tinted sections and dark overlay. F4 identifies preset, field resolution, swap-chain precision/HDR/nits; F5 uses DXGI measured cadence. |
| All supported keys give upper-left feedback | Actions have feedback mapping; direct K/L and nits/Scroll Lock paths set feedback. Quit naturally exits; opening the layout menu is itself feedback. No claim of exhaustive latest visual inspection. |
| Greater than 120 graphical FPS only by choice | Bracket adjustment to 1000 and common menu presets to 500. Decade defaults max 120. ANSI exception above. |
| Alt+D wallpaper, independent/same/span | Focused shortcut enters wallpaper; all-monitor modes, shared scenes/canvas and monitor-specific outputs. Tray restores windowed placement. Historical mixed 120/60/30 Hz HDR+SDR evidence exists. |
| Ctrl+Alt+S menu disabled with one monitor | Both menu taxonomy and focused shortcut route to layout menu. |
| Geometry move/grow/reset and persistence | Both keypad/main arrows/plus/minus; INI geometry. Span centers require explicit save keyed by monitor identities/positions/resolutions, shared across fullscreen/wallpaper. Other centers and scale autosave. |
| Speed and duration not automatically saved | Explicit menu save actions; transition dialog Apply this run versus Save defaults; session/default reports exist. |
| HDR enhancement and movable split | Expanded gamut/shoulder, original/enhanced split, mouse divider, smooth gradient and simulated precision comparison. HDR10+ and Ctrl+T qualifications above. |
| Nits CLI/defaults; cycling and reported maximum | --nits and --set-default-nits; friendlier nits acknowledgment/newline; Alt+N 1500/3000; Ctrl+Alt+N 600/1500/3000. Per-monitor feedback reports Windows maximum. Saved installation default is documented as 1500. |
| HDR tone mapping and palette variety research | GPU ramps/FP16/PQ/live signal evidence under classic-hdr-2026-12-10; optional vivid grayscale treatment. Physical emission still unmeasured. |
| Console help holds animation then help separately | Indefinite intro until application key event, then separate held help; modifiers/Alt screenshot combination ignored; title advances one cell with nominal five-second traversal. Tests show waiting and restoration. Styling exception above. |
| ANSIWarp title, controls, quit | Interactive terminal field and ANSiWarp title; ANSI italic where VT available; Q confirmation, Ctrl+C/Break cleanup, keyboard summary and many graphical control equivalents. Host fullscreen/multi-monitor/HDR limitations explicitly signaled. |
| Launch ANSIWarp from tray/app | Windows Terminal fullscreen preferred; separate maximized console/fullscreen fallback. WT argument stub and fallback tests retained; successful fullscreen still depends on terminal host support. |
| Start with Windows | Opt-in Settings checkbox, per-user startup registration; test restores registry state. |
| README sync only at startup | readme_sync implementation, backed-up replacement and timestamp arbitration; readme-sync test. |
| Nits test launch/menu/Space gate | Separate process/window; comparison chosen HDR monitor; Space gate. |
| Nits test single/three columns, 1/2/3 stretching | S enters all three targets, 1/2/3 hide/show and remaining columns fill output; same frozen scene and palette. 1.18.3 report passed. |
| Nits test P, Shift+P/Backspace, C/Shift+C, Q, Space, save after | Shared history/palette, key summary toggle, explicit finish save-default choice. 1.18.3 live capture/pixel checks passed without changing INI. |
| Upstream/other-port redundancy research | COMPARISON-RESEARCH.md surveys AcidWarp ports, Lively and MilkDrop, with pinned classic comparison and live older-SDL evidence. It is a dated survey, not a claim of an exhaustive current web search. |
| Reproducible local build, release notes, runnable paths | Maintained MSVC builder and dependency instructions, version resources, immutable EXEs/notes and release parity for 1.18.3. Download text still uses a placeholder repository URL: public hosting/publishing was not established or requested as an explicit release action. |

## Later instructions that supersede earlier ones

- Initial five-second intro was replaced by animation until a key, then help until another key.
- Ctrl+Alt+Numpad Plus was later allocated to geometry growth alongside main-keyboard plus; enhanced comparison uses Ctrl+Alt+T.
- Alt+D now enters wallpaper and tray explicitly returns to windowed, following the later clarification; it is not treated as a missing wallpaper toggle.
- Initial request to always save geometry was refined: spanning center and duration/speed require explicit saves.
- Backspace means previous pattern, not previous decade.
- The nits test starts single-view because that was the stated preference; S provides the three-column comparison.
- 1500 nits replaced the earlier requested 3000 saved default.

## Suggested follow-up order

1. Move favorite palette data into readable INI with migration; keep registry fallback for existing installs.
2. Align ANSI frame-cap choices and help styling/documentation with actual supported behavior.
3. Make Ctrl+T's precision-versus-HDR semantics explicit, or supply a precision-only HDR-preserving mode.
4. Refresh full application regression coverage and perform a coordinated actual Explorer restart test.
5. Treat HDR10+ metadata as a separate feasibility/implementation task, not a completed renderer feature.
