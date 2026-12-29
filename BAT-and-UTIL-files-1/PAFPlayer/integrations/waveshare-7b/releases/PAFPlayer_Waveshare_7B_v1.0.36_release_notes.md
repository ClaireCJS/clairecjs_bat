# Waveshare 7B firmware v1.0.36

Retains v1.0.35 whole-song timelines and prewarmed glyphs. Adds GET /device and PC-only POST /manage/reboot and /manage/update for targeted fleet controls. Updates verify the requested SHA-256 digest and preserve NVS. The fleet web service on PC port 36662 supplies the selected app-only image.

RGB creation and rendering now run on CPU1, reducing cross-core PSRAM copy contention. The driver uses missed-transfer detection and VSYNC recovery instead of unconditional DMA reset every frame. The 20 MHz pixel clock remains. Timing extrapolates cached status samples older than two seconds correctly, avoiding clock rewinds caused by the previous cap. Status JSON allocations and firmware transfer buffers use PSRAM; HTTP receive buffers are reduced to 1 KiB to preserve internal Wi-Fi/DMA heap. Firmware send/receive timeouts allow 15 seconds for transient stalls. Device diagnostics include signal strength and internal/PSRAM free memory. Existing local and swarm settings retain their formats.

Use the app binary for a peer update or the full image for a first installation. The v1.0.29 screenshot helper is compatible.