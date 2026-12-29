"""Update firmware documentation and preserve text encoding with verified backups."""
from pathlib import Path
import re
import runpy

root = Path(__file__).resolve().parents[1]
fw = root/'integrations/waveshare-7b'
write = runpy.run_path(str(root/'tools/prepare_waveshare_fleet.py'))['write']
p = fw/'main/main.c'
text = p.read_text(encoding='utf-8-sig')
text = re.sub(r'Upside-down mount \(180[^)]*\)', 'Upside-down mount (180 deg)', text)
write(p, text)
p = fw/'README.md'
text = p.read_text(encoding='utf-8-sig')
while True:
    try:
        repaired = text.encode('cp1252').decode('utf-8')
    except (UnicodeError, LookupError):
        break
    if repaired == text: break
    text = repaired
text = text.replace('The lyrics area falls back to **Artist - Song** when a lyric is unavailable. The upcoming timed lyric appears underneath.',
    'The header retains **Artist - Song** while the middle stays blank between song lyrics. Previous and upcoming timed lyrics flank the current line.')
text = text.replace('The clock sits at the lower right of the header, beside the album information.',
    'The local clock sits at the lower left of the screen.')
text = text.replace('The title and clock use a deeper magenta.', 'Header and clock colors are configurable per screen or across the swarm.')
text = text.replace('v1.0.34','v1.0.39')
text += '''
## Cue scheduling and scanout diagnostics (v1.0.39)

The display uses a conservative 24 MHz pixel clock and restores the vendor's
45-line vertical sync pulse. Small cache-writeback chunks keep DMA refill
interrupts serviceable during large image updates. Upcoming lines are prepared
in PSRAM for all four previous/next-line visibility combinations, prioritizing
the expected upcoming geometry. Two entries per combination retain the current
and next layouts. Latin character positioning walks each row once; scripts
requiring bidi reordering retain LVGL positioning.

Glyph images scale directly into the framebuffer. Rendering culls glyphs outside
the dirty highlight strip and retains direct prepared-glyph pointers. Full artwork
repaints and background preparation avoid the upcoming cue boundary. UI sampling
and LVGL refresh use a 5 ms period; diagnostic logging runs outside the render task.

The tested binary includes an optional RGB driver probe. GET `/device` reports
`rgb_frames`, `rgb_underruns`, and `rgb_max_frame_us`. USB `PAF_STATS` reports the
same counters. A zero frame count means the probe is absent, not proof of zero
underruns. To reproduce diagnostic builds, run
`python -B tools/enable_scanout_probe.py --idf-root <ESP-IDF directory>` before
building. The tool validates the driver and makes a verified sibling backup
before adding a weak telemetry hook; it does not change recovery decisions.

USB `PAF_LAYOUT_TEST` compares cached positions against LVGL label positioning for
short, wrapped, multiline, accented and kerned text. The hardware stress test is
`tests/test_v39_timing_scanout.py`; it uses original test text and the authorized
current artwork while leaving PAFPlayer transport untouched. Reports belong in
`PAFPlayer/tests/reports/`. Use app-only peer/fleet updates for existing displays.
The USB app-only flasher requires an explicitly verified active AppOffset to avoid
writing the wrong OTA slot.
'''
write(p, text)
p = fw/'THIRD-PARTY-NOTICES.md'
text = p.read_text(encoding='utf-8-sig')
text += '\n- The 45-line vertical sync pulse follows [Waveshare\'s reference 7B driver](https://github.com/waveshareteam/ESP32-S3-Touch-LCD-7B/blob/master/examples/Arduino/examples/06_LCD/rgb_lcd_port.cpp). v1.0.39 uses a conservative 24 MHz clock with those porch and sync widths.\n'
write(p, text)
