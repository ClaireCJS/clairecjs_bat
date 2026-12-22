# Waveshare 7B firmware v1.0.24

The clock is aligned with the title row and right-aligned 18 pixels from the display edge. It hides while the Settings button is visible.

The RGB pixel clock runs at 24 MHz, and lyric repaint requests run closer to the panel refresh rate. The recovery task skips its extra redraw when ordinary playback is already producing frames. These changes reduce display memory contention that can cause a brief whole-image shift.

The app-only image preserves saved network settings. The v1.0.18 USB screenshot helper remains compatible.