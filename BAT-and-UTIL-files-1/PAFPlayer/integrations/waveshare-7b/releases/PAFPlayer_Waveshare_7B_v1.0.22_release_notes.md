# Waveshare 7B firmware v1.0.22

The display checks its panel every five seconds. It reapplies the backlight configuration, requests a redraw, and asks the RGB driver to restart scanout when a requested refresh has stalled. Wi-Fi and PAFPlayer playback continue while this runs.

Song titles stay in the header through lyric gaps, including tracks without lyrics. The main line, preview, and header use a stronger black outline over the artwork. The movie subtitle gap rule is unchanged.

The app-only image preserves saved network settings. The v1.0.18 USB screenshot helper remains compatible.