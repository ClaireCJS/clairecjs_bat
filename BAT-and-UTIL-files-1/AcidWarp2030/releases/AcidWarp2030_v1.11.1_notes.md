# AcidWarp2030 1.11.1

All five decade fields fill the fullscreen monitor. The 1990s field is still 320×200 and uses the exact upstream integer pattern at the default center and size. Moved or resized classic warps are generated inside the 320×200 field, then enlarged to the output. This prevents black margins and aspect bars, including during the brief fallback while a higher-resolution field is prepared. F4 reports 320×200 when the 1990s field is active.

This release also includes the 1.11.0 additions: the explicit F4 decade/resolution/color-depth/HDR banner, two-column F1 help, selectable frame caps above the default 120 FPS, and decade/nits menu presets. The original 1.11.0 build was not issued as a versioned release.

Verification: Windows build succeeded. The interactive fullscreen smoke test passed on a 3840×2160, 120 Hz monitor. Captured edge pixels were lit across the entire monitor in 1990s (320×200), 2000s (1024×760), 2010s (1280×720), and 2020s (1920×1080) modes with a saved warp scale of 0.289664. 1990s presented at 30 FPS; 2030s fullscreen presented at approximately 120 FPS in the smoke test. HDR output remains scRGB FP16 on the HDR monitor; the application does not generate HDR10+ dynamic metadata.
