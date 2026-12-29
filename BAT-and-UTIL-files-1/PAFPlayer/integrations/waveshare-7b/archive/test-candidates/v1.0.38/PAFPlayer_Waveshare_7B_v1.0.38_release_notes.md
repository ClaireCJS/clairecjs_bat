# Waveshare 7B firmware v1.0.38

Uses a conservative 24 MHz pixel clock with Waveshare's 45-line vertical sync pulse. RGB setup stays on the LVGL core; Wi-Fi initializes on CPU0. Missed-transfer recovery remains enabled. Optional IRAM telemetry records real VSYNC frames and DMA underruns through GET /device and the USB PAF_STATS command.

Upcoming lyric geometry uses a two-way cache in external RAM for all four previous/next-line visibility combinations. Latin text positioning walks each row once; the device self-test compares positions against LVGL's own label layout. Cue changes apply cached geometry. Cached glyph images scale directly into the framebuffer, eliminating the full-line ARGB transform layer. Timing logs run on CPU0 rather than blocking the render task. UI sampling and LVGL refresh periods are 5 ms.

Retains the complete song timeline, glyph outlines, fleet management, clock and saved settings. Use the app-only image for peer or fleet updates. The USB flasher requires an explicitly verified AppOffset for app-only updates to avoid overwriting the wrong OTA slot.

Validation is recorded in ../../tests/reports. The v37 stress test uses original synthetic timed text and the user's current artwork, leaving PAFPlayer transport untouched. Physical panel alignment still requires observation; framebuffer screenshots alone cannot detect scanout displacement.