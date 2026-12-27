# Waveshare 7B firmware v1.0.26

The display recovery task requests a small redraw when rendering is idle and checks whether it completes. It retries RGB scanout when the probe stalls. If rendering or panel-control communication repeatedly fails after startup, the board restarts automatically and logs the reason over USB. A screenshot captures the framebuffer, so it cannot confirm that the physical LCD is lit.

The app-only image preserves saved Wi-Fi and player settings.