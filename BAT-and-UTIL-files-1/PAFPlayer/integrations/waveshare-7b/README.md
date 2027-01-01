# PAFPlayer Waveshare 7B display

Firmware for the **Waveshare ESP32-S3-Touch-LCD-7B, SKU 31726**. The 1024×600 display draws album art, artist, song, album, and a timed karaoke highlight. The header retains **Artist - Song** while the middle stays blank between song lyrics. Previous and upcoming timed lyrics flank the current line.

On first boot, enter your 2.4 GHz Wi-Fi details on the touchscreen. The default PAFPlayer address is `192.168.0.17` on port `666`. **Settings** lets you edit the address and choose the background, text, and sung lyric colors. The sung lyric color accepts **Rainbow** or a hex color. The screen saves your settings and resumes its lyrics view automatically on later power-ups.

Long titles wrap and use a smaller font to fit. In the display's gear menu, set **Clock corner** to any corner or **Hidden**, and **Clock style** to **Digital** or **Analog (ticking seconds)**. The default is digital at the lower left. Clock-only changes apply as soon as you tap **Save**. Clock placement and style are saved separately for each display. Header and clock colors are configurable per screen or across the swarm.

## Display-requested updates and player recovery (v1.0.61)

The Settings screen includes **Ask PAFPlayer to update**. It queues a request to the configured PC; the PC's fleet service targets the requesting display and serves its currently selected release. The existing OTA digest check runs before boot selection. If a swarm leader fails four status polls, the display falls back to the configured PC and LAN discovery; it retries that peer after 30 seconds.

## USB release

The [v1.0.61 recovery and update-request build](releases/PAFPlayer_Waveshare_7B_v1.0.61_release_notes.md) is an app-only update for existing installations.

See [v1.0.49 release notes](releases/PAFPlayer_Waveshare_7B_v1.0.49_release_notes.md). Use the full image for a first installation and the app-only image for updates to an existing PAFPlayer 7B installation.

## Build

Install PlatformIO Core and run `pio run -e waveshare_7b` from this folder. The project pins the ESP32 platform, ESP-IDF, and display libraries. It reads the running PAFPlayer service over the local network, including `/api/status` and `/api/art`. The PC can use Ethernet.

[Third-party notices](THIRD-PARTY-NOTICES.md)

## Cue scheduling and scanout diagnostics (v1.0.49)

After cold startup, the display uses the vendor 30 MHz pixel clock and restores the vendor's
45-line vertical sync pulse. Small cache-writeback chunks keep DMA refill
interrupts serviceable during large image updates. Upcoming lines are prepared
in PSRAM for all four previous/next-line visibility combinations, prioritizing
the expected upcoming geometry. Two entries per combination retain the current
and next layouts. Latin character positioning walks each row once; scripts
requiring bidi reordering retain LVGL positioning.

Glyph outlines and fills use compact 8-bit alpha masks and scale directly into the framebuffer. Header, clock, and caption shadows cache both full-line masks and reusable character masks. Ellipsized labels retain their original strings separately, preventing repeated invalidation of unchanged captions. Rendering culls glyphs outside
the dirty highlight strip and retains direct prepared-glyph pointers. Full artwork
repaints and background preparation avoid the upcoming cue boundary. UI sampling
and LVGL refresh use a 5 ms period; diagnostic logging runs outside the render task.

The release binary includes an optional RGB driver probe. GET `/device` reports
`rgb_frames`, `rgb_underruns`, and `rgb_max_frame_us`. USB `PAF_STATS` reports the
same counters. A zero frame count means the probe is absent, not proof of zero
underruns. To reproduce diagnostic builds, run
`python -B tools/enable_scanout_probe.py --idf-root <ESP-IDF directory>` before
building. The tool validates the driver and makes a verified sibling backup
before adding a weak telemetry hook; it does not change recovery decisions.

USB `PAF_LAYOUT_TEST` compares cached positions against LVGL label positioning for
short, wrapped, multiline, accented and kerned text. The hardware stress test is
`tests/test_v49_timing_scanout.py`; it uses original test text and the authorized
current artwork while leaving PAFPlayer transport untouched. Reports belong in
`PAFPlayer/tests/reports/`. Use app-only peer/fleet updates for existing displays.
The USB app-only flasher requires an explicitly verified active AppOffset to avoid
writing the wrong OTA slot.

HTTP clock samples are smoothed only for continuous playback to reject arrival jitter; seeks, pauses, speed changes, and track changes reset immediately. The complete song timeline remains cached, with upcoming geometry and caption shadows prepared before cue changes.

## Soft letter halos and startup sequencing (v1.0.49)

The shadow masks retain their dense inner outline and add a stronger feathered
halo using three separable radius-two blur passes. This is prepared once per
cached glyph, never on each highlight tick. The mask remains transparent between
words and beyond the individual letters; there is no rectangular lyric backdrop.
The same approach supports the header, clock and adjacent lyric lines.

Artwork decoding waits for the first text frame to finish rendering for a new
track. Native-size JPEG output transfers directly to the displayed image instead
of allocating and copying a second full-screen buffer. The panel recovery task
uses a PSRAM stack so low internal RAM cannot silently prevent it from starting.

Startup diagnostics expose rgb_first_underrun_ms, rgb_last_eof and
rgb_expected_eof alongside the existing counters. No startup frames are excluded
or erased from the underrun count. tests/test_startup_scanout.py checks repeated
hardware resets against live PAFPlayer, while test_v49_timing_scanout.py requires
successful artwork changes as well as prepared, timely cue transitions.

Cold startup uses a 12 MHz scanout guard until the full-song character caches, first text frame, and initial artwork are ready. The panel then switches at VSYNC to the normal 30 MHz clock. Character prewarming includes the current-line and adjacent-line fonts, and predecoded next-track art can still be published immediately.

Two native-size artwork buffers are reserved before glyph caches are created. Image ownership transfers between the decoder, queue, and renderer without fragmenting the remaining PSRAM. A decoded next cover may be released to prioritize an artwork replacement; its encoded payload stays available for sharing and redecoding.

Artwork replacement repaints 32-row bands between imminent lyric boundaries, avoiding a monolithic full-screen repaint. Smaller prefetched covers expand backward in place inside a reserved buffer, retaining next-song preloading without a third full image allocation. The in-place RGB565 scaling test covers padded rows and odd output widths.

At normal scanout speed, artwork bands pause for the final 650 ms before a cue, leaving the render task free for its boundary. Clock digit shadows are warmed during startup. The stress harness waits for normal-speed startup completion before resetting the synthetic test timeline, while retaining underrun counters from the entire boot.
