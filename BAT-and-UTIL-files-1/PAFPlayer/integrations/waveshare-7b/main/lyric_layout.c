#include "lyric_layout.h"
#include <string.h>
#include "esp_heap_caps.h"
#include "src/misc/lv_text_private.h"

static lyric_layout_t *layouts;
static lv_obj_t *measurement_label;
static unsigned generation;

bool lyric_layout_init(lv_obj_t *screen)
{
    layouts = heap_caps_calloc(8, sizeof(*layouts), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (!layouts) return false;
    measurement_label = lv_label_create(screen);
    // Off-screen rather than hidden: LVGL must resolve its actual content width.
    lv_obj_set_pos(measurement_label, -4096, 0);
    lv_obj_set_style_text_font(measurement_label, &lv_font_montserrat_48, 0);
    lv_obj_set_style_text_align(measurement_label, LV_TEXT_ALIGN_CENTER, 0);
    lv_obj_set_style_opa(measurement_label, LV_OPA_TRANSP, 0);
    return true;
}

static lyric_layout_t *find_layout(unsigned slot, const char *text, int width, int height,
                        int max_scale, int spacing, int extra_height)
{
    if (!layouts || slot >= 4) return NULL;
    for (unsigned way = 0; way < 2; ++way) {
        lyric_layout_t *p = &layouts[slot * 2 + way];
        if (p->valid && p->available_width == width && p->available_height == height &&
            p->max_scale == max_scale && p->spacing == spacing && p->extra_height == extra_height &&
            !strcmp(p->text, text)) return p;
    }
    return NULL;
}

bool lyric_layout_ready(unsigned slot, const char *text, int width, int height,
                        int max_scale, int spacing, int extra_height)
{
    return find_layout(slot, text, width, height, max_scale, spacing, extra_height) != NULL;
}

const lyric_layout_t *lyric_layout_prepare(unsigned slot, const char *text, int width,
                        int height, int max_scale, int spacing, int extra_height)
{
    if (!layouts || slot >= 4 || strlen(text) >= TEXT_CAPACITY) return NULL;
    lyric_layout_t *p = find_layout(slot, text, width, height, max_scale, spacing, extra_height);
    if (p) { p->last_used = ++generation; return p; }
    p = &layouts[slot * 2];
    if (p->valid && (!p[1].valid || p[1].last_used < p->last_used)) ++p;
    p->valid = false;
    p->available_width = width; p->available_height = height;
    p->max_scale = max_scale; p->spacing = spacing; p->extra_height = extra_height;
    strcpy(p->text, text);
    lv_point_t measured;
    p->scale = max_scale;
    for (;;) {
        p->width = width * 256 / p->scale;
        lv_text_get_size(&measured, text, &lv_font_montserrat_48, 0, spacing, p->width, LV_TEXT_FLAG_NONE);
        measured.y += extra_height;
        if ((measured.y * p->scale / 256 <= height && measured.x <= p->width) || p->scale <= 128) break;
        p->scale -= 16;
    }
    p->height = LV_MIN(measured.y, height * 256 / p->scale);
    p->count = 0;
    bool bidi = false;
    for (uint32_t byte = 0; text[byte];) {
        uint32_t cp = lv_text_encoded_next(text, &byte);
        if (cp >= 0x590 && cp <= 0x8ff) bidi = true;
    }
    if (bidi) {
        // Preserve LVGL's bidi positioning for scripts needing reordering.
        lv_obj_set_style_text_line_space(measurement_label, spacing, 0);
        lv_label_set_text_static(measurement_label, p->text);
        lv_obj_set_size(measurement_label, p->width, p->height);
        lv_obj_update_layout(measurement_label);
        for (uint32_t byte = 0; text[byte] && p->count < TEXT_CAPACITY; p->count++) {
            p->glyphs[p->count].codepoint = lv_text_encoded_next(text, &byte);
            lv_label_get_letter_pos(measurement_label, p->count, &p->glyphs[p->count].pos);
        }
    } else {
        // Walk each row once instead of rescanning the whole string per letter.
        lv_text_attributes_t attributes = {.max_width = p->width, .line_space = spacing};
        uint32_t byte = 0;
        int y = 0;
        while (text[byte] && p->count < TEXT_CAPACITY) {
            const uint32_t row = byte;
            uint32_t length = lv_text_get_next_line(text + row, LV_TEXT_LEN_MAX,
                &lv_font_montserrat_48, NULL, &attributes);
            if (!length) break;
            const uint32_t end = row + length;
            const int row_width = lv_text_get_width(text + row, length, &lv_font_montserrat_48, &attributes);
            int x = p->width / 2 - row_width / 2;
            while (text[byte] && byte < end && p->count < TEXT_CAPACITY) {
                const uint32_t cp = lv_text_encoded_next(text, &byte);
                uint32_t peek = byte;
                const uint32_t next = lv_text_encoded_next(text, &peek);
                p->glyphs[p->count++] = (lyric_glyph_t){.pos = {x, y}, .codepoint = cp};
                x += lv_font_get_glyph_width(&lv_font_montserrat_48, cp, next);
            }
            y += lv_font_montserrat_48.line_height + spacing;
        }
    }
    p->sweep = 0;
    for (unsigned i = 0; i < p->count; i++) {
        int advance = i + 1 < p->count && p->glyphs[i+1].pos.y == p->glyphs[i].pos.y ?
            p->glyphs[i+1].pos.x - p->glyphs[i].pos.x :
            lv_font_get_glyph_width(&lv_font_montserrat_48, p->glyphs[i].codepoint, 0);
        p->glyphs[i].advance = advance > 0 ? advance : 0;
        p->glyphs[i].start = p->sweep;
        p->sweep += p->glyphs[i].advance;
    }
    p->valid = true;
    p->last_used = ++generation;
    return p;
}

unsigned lyric_layout_self_test(void)
{
    static const char *const cases[] = {
        "A short row.",
        "Preparing this longer upcoming line before it appears avoids layout work at the boundary.",
        "One row now\nand another row below.",
        "Caf\xc3\xa9 lights and ordinary letters stay in place.",
        "AV To Wi - kerning and punctuation.",
    };
    const int heights[] = {448, 318, 371, 241};
    unsigned mismatches = 0;
    for (unsigned slot = 0; slot < 4; ++slot) {
        for (unsigned test = 0; test < sizeof(cases)/sizeof(cases[0]); ++test) {
            const lyric_layout_t *layout = lyric_layout_prepare(slot, cases[test], 976, heights[slot], 640, 9, 0);
            if (!layout) { ++mismatches; continue; }
            lv_obj_set_style_text_line_space(measurement_label, 9, 0);
            lv_label_set_text_static(measurement_label, layout->text);
            lv_obj_set_size(measurement_label, layout->width, layout->height);
            lv_obj_update_layout(measurement_label);
            for (unsigned i = 0; i < layout->count; ++i) {
                lv_point_t reference;
                lv_label_get_letter_pos(measurement_label, i, &reference);
                if (reference.x != layout->glyphs[i].pos.x || reference.y != layout->glyphs[i].pos.y)
                    ++mismatches;
            }
        }
    }
    return mismatches;
}
