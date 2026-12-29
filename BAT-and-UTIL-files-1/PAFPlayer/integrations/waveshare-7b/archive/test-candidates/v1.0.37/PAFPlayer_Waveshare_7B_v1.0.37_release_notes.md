# Waveshare 7B firmware v1.0.37

Restores Waveshare's documented 30 MHz pixel clock and 45-line vertical sync pulse. RGB setup stays on the LVGL core; Wi-Fi initializes on CPU0. Missed-transfer recovery remains enabled. Optional IRAM telemetry records real VSYNC frames and DMA underruns through GET /device and the USB PAF_STATS command.

Upcoming lyric geometry is prepared in external RAM for all four previous/next-line visibility combinations. Cue changes apply the cached positions, scale and sweep instead of doing repeated text measurement and per-letter layout. UI sampling and LVGL refresh periods are 5 ms.

Retains the complete song timeline, glyph outlines, fleet management, clock and saved settings. Use the app-only image for peer or fleet updates. The USB flasher requires an explicitly verified AppOffset for app-only updates to avoid overwriting the wrong OTA slot.

Validation is recorded in ../../tests/reports. The v37 stress test uses original synthetic timed text and the user's current artwork, leaving PAFPlayer transport untouched. Physical panel alignment still requires observation; framebuffer screenshots alone cannot detect scanout displacement.