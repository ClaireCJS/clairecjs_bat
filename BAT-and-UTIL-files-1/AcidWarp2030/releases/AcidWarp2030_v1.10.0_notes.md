# AcidWarp2030 1.10.0

Backspace returns to the previous pattern, retaining its seed, generated classic image and saved palette state. Up to 64 previous patterns are retained per scene for the current run. Independent monitor scenes have independent histories. An active transition must finish before another next/back request.

Both app and tray menus expose Settings → Time between patterns and fading. Pattern hold, fade and experimental crossfade accept a fixed number or random range. Explanations update as values are typed, including “Random fade length between 10 and 30 seconds”. Apply this run does not save; Save defaults applies and writes the three settings to the INI. Invalid/reversed ranges disable apply/save. Defaults remain 20-second hold, 3-second total fade, zero crossfade.

Fade length covers fade-out plus fade-in. Crossfade above zero replaces the black fade and blends a frozen outgoing frame into the incoming animation; it uses one extra GPU frame texture per view. Outgoing overlays can also blend briefly, which is part of its experimental status. HDR FP16 and PQ paths blend in linear light. Recreating a view mid-transition can cut directly to the incoming image. ANSiWarp supports history and reads saved transition settings too.

Folder layout follows the standard from PAFPlayer's AGENTS.md. Test builders move to tools/. The runnable SDL baseline and original DOS implementation are preserved under archive/, with build/timing notes in docs/references. The root README and full manual were reviewed to remove stale help/fade, comparison-mode and build-path claims. Legacy test probes with old configuration assumptions are identified in the manual.

Verification passed: fixed/random/zero transitions, exact seed/image history restoration, original 18.2065 Hz palette timing at 30/60/120/144 fps, FP16/PQ GPU crossfade readback, native settings/validation/persistence, independent wallpaper histories and crossfades on three mixed HDR/SDR monitors, ANSiWarp Backspace and controls, and two-stage console help. All relocated test builders compiled successfully. User INI preferences were preserved.

Palette update timing remains independent of presented FPS. Automatic and requested pattern changes now share configurable elapsed-time transitions.
