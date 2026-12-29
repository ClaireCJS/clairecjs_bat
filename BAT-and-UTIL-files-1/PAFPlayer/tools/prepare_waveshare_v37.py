"""Install cue prelayout and optional RGB trace hooks with verified backups."""
from pathlib import Path
import runpy

ROOT = Path(__file__).resolve().parents[1]
FW = ROOT/'integrations/waveshare-7b'
write = runpy.run_path(str(ROOT/'tools/prepare_waveshare_fleet.py'))['write']

p = FW/'main/main.c'
s = p.read_text(encoding='utf-8-sig')
s = s.replace('#include "song_cache.h"', '#include "song_cache.h"\n#include "lyric_layout.h"', 1)
a = s.index('static struct {\n    lv_point_t pos;\n    uint32_t codepoint;')
b = s.index('static unsigned glyph_count;', a)
s = s[:a]+'static lyric_glyph_t *glyphs;\n'+s[b:]
helper = '''static void prepare_upcoming_layout(void)
{
    if (current.state != TRACK_ACTIVE) return;
    char next[TEXT_CAPACITY];
    normalize_display_text(next, sizeof(next), player_next_lyric(&current));
    if (!next[0]) return;
    const bool emoji = current.reverse_emoji && player_emoji_atlas();
    const int spacing = emoji ? FRAME_EMOJI_SIZE + 4 : 9;
    for (unsigned slot = 0; slot < 4; ++slot) {
        const int top = slot & 2 ? PREVIOUS_BOTTOM + PREVIEW_GAP : LYRIC_TOP;
        const int bottom = slot & 1 ? PREVIEW_TOP - PREVIEW_GAP : LYRIC_BOTTOM;
        if (!lyric_layout_ready(slot, next, SCREEN_WIDTH - 48, bottom - top, 640,
                spacing, emoji ? FRAME_EMOJI_SIZE : 0)) {
            lyric_layout_prepare(slot, next, SCREEN_WIDTH - 48, bottom - top, 640,
                spacing, emoji ? FRAME_EMOJI_SIZE : 0);
            break; // One bounded background preparation per callback.
        }
    }
}

'''
anchor = 'static void update_metadata_label(lv_obj_t *label, const char *text)\n{'
assert s.count(anchor) == 1
s = s.replace(anchor, helper+anchor)
s = s.replace('if (!resized && !content_changed && rendered_edge == (size_t)(progress * sweep_width)) return;',
'''if (!resized && !content_changed && rendered_edge == (size_t)(progress * sweep_width)) {
        prepare_upcoming_layout();
        return;
    }''')
a = s.index('        const int available = SCREEN_WIDTH - left - 24;', s.index('static void refresh_display('))
b = s.index('        layout_emoji(atlas, font);', a)
s = s[:a]+'''        const lv_font_t *font = &lv_font_montserrat_48;
        const int spacing = atlas ? FRAME_EMOJI_SIZE + 4 : 9;
        const unsigned slot = (top != LYRIC_TOP ? 2 : 0) | (bottom != LYRIC_BOTTOM ? 1 : 0);
        const bool prelayout = lyric_layout_ready(slot, line, SCREEN_WIDTH - 48, bottom - top,
            lyric ? 640 : 256, spacing, atlas ? FRAME_EMOJI_SIZE : 0);
        const lyric_layout_t *layout = lyric_layout_prepare(slot, line, SCREEN_WIDTH - 48,
            bottom - top, lyric ? 640 : 256, spacing, atlas ? FRAME_EMOJI_SIZE : 0);
        if (!layout) return;
        lv_obj_set_style_text_line_space(line_group, spacing, 0);
        lv_label_set_text_static(line_group, rendered_line);
        lv_obj_set_size(line_group, layout->width, layout->height);
        lv_obj_set_style_transform_scale_x(line_group, layout->scale, 0);
        lv_obj_set_style_transform_scale_y(line_group, layout->scale, 0);
        lv_obj_set_x(line_group, left);
        const int line_y = top - LYRIC_TOP + (bottom - top - layout->height * layout->scale / 256) / 2;
        lv_obj_set_y(line_group, line_y);
        glyph_count = layout->count;
        memcpy(glyphs, layout->glyphs, glyph_count * sizeof(*glyphs));
        sweep_width = layout->sweep;
'''+s[b:]
s = s.replace('ESP_LOGI(TAG, "Lyric preparation %.1f ms, cached=%d",\n                 (esp_timer_get_time() - prepare_started) / 1000.0, lyric_bitmap_ready);',
'''ESP_LOGI(TAG, "Lyric preparation %.1f ms, cached=%d prelayout=%d",
                 (esp_timer_get_time() - prepare_started) / 1000.0, lyric_bitmap_ready, prelayout);''')
s = s.replace('    else invalidate_highlight_strip(before, rendered_edge);',
              '    else invalidate_highlight_strip(before, rendered_edge);\n    prepare_upcoming_layout();')
s = s.replace('    create_lyrics_screen();',
              '    create_lyrics_screen();\n    ESP_ERROR_CHECK(lyric_layout_init(lyrics_screen) ? ESP_OK : ESP_ERR_NO_MEM);')
s = s.replace('lv_timer_create(refresh_display, 25, NULL);', 'lv_timer_create(refresh_display, 5, NULL);')
write(p, s)
p = FW/'build-tools/release-build-1.0.30-release/sdkconfig'
write(p, p.read_text().replace('CONFIG_LV_DEF_REFR_PERIOD=25','CONFIG_LV_DEF_REFR_PERIOD=5'))

# Optional, version-guarded telemetry. It does not alter the driver's recovery
# decisions. Builds without this hook report zero frames, never a false pass.
p = FW/'build-tools/pio-core310/packages/framework-espidf/components/esp_lcd/rgb/esp_lcd_panel_rgb.c'
s = p.read_text(encoding='utf-8-sig')
if 'paf_rgb_frame_probe' not in s:
    anchor = 'static IRAM_ATTR void lcd_rgb_panel_try_restart_transmission(esp_rgb_panel_t *panel)'
    assert s.count(anchor) == 1
    s = s.replace(anchor, 'extern void paf_rgb_frame_probe(unsigned completed, unsigned expected) __attribute__((weak));\n'+anchor)
    anchor = '    if (panel->bb_eof_count < panel->expect_eof_count) {'
    assert s.count(anchor) == 1
    s = s.replace(anchor, '    if (paf_rgb_frame_probe) paf_rgb_frame_probe(panel->bb_eof_count, panel->expect_eof_count);\n'+anchor)
    write(p, s)
print('Prepared v1.0.37 prelayout and RGB telemetry')
