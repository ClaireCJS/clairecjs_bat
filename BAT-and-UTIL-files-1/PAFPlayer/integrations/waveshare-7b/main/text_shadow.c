#include "text_shadow.h"
#include "text_halo.h"
#include "alpha_scale.h"
#include "player.h"
#include <stdlib.h>
#include <string.h>
#include <stdatomic.h>
#include "esp_heap_caps.h"
#include "src/misc/lv_area_private.h"
#include "src/misc/lv_text_private.h"
#include "src/misc/cache/instance/lv_image_cache.h"
#include "src/misc/cache/instance/lv_image_header_cache.h"

typedef struct {
    bool valid;
    unsigned used;
    int width, height, line_space, letter_space, align, bidi;
    bool wrap;
    const lv_font_t *font;
    char text[TEXT_CAPACITY];
    char raw_text[TEXT_CAPACITY];
    uint8_t *pixels;
    size_t capacity;
    lv_image_dsc_t image;
    lv_point_t ink_offset;
} shadow_t;

static shadow_t *shadows;
static lv_obj_t *canvas;
static lv_obj_t *caption_measure;
static const text_shadow_offset_t *outline;
static unsigned outline_count, generation;
static atomic_uint cache_hits, cache_misses;
typedef struct {
    uint32_t codepoint;
    const lv_font_t *font;
    lv_image_dsc_t image;
    uint8_t *pixels;
} shadow_glyph_t;
static shadow_glyph_t *glyph_cache;
static unsigned glyph_count;
static lv_obj_t *glyph_canvas;

bool text_shadow_init(lv_obj_t *screen, const text_shadow_offset_t *offsets, unsigned count)
{
    shadows = heap_caps_calloc(7, sizeof(*shadows), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (!shadows) return false;
    glyph_cache = heap_caps_calloc(384, sizeof(*glyph_cache), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (!glyph_cache) { free(shadows); shadows = NULL; return false; }
    glyph_canvas = lv_canvas_create(screen);
    lv_obj_add_flag(glyph_canvas, LV_OBJ_FLAG_HIDDEN);
    canvas = lv_canvas_create(screen);
    lv_obj_add_flag(canvas, LV_OBJ_FLAG_HIDDEN);
    caption_measure = lv_label_create(screen);
    lv_obj_set_pos(caption_measure, -4096, 0);
    lv_obj_set_style_opa(caption_measure, LV_OPA_TRANSP, 0);
    lv_label_set_long_mode(caption_measure, LV_LABEL_LONG_DOT);
    outline = offsets; outline_count = count;
    return true;
}

static shadow_glyph_t *shadow_glyph(const lv_font_t *font, uint32_t cp, bool prepare)
{
    for (unsigned i = 0; i < glyph_count; ++i)
        if (glyph_cache[i].font == font && glyph_cache[i].codepoint == cp) return &glyph_cache[i];
    if (!prepare || glyph_count == 384) return NULL;
    const unsigned width = lv_font_get_glyph_width(font, cp, 0) + 2 * TEXT_HALO_PAD;
    const unsigned height = font->line_height + 2 * TEXT_HALO_PAD;
    const unsigned stride = lv_draw_buf_width_to_stride(width, LV_COLOR_FORMAT_L8);
    const size_t bytes = stride * height;
    uint8_t *pixels = heap_caps_aligned_alloc(64, bytes, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (!pixels) return NULL;
    lv_canvas_set_buffer(glyph_canvas, pixels, width, height, LV_COLOR_FORMAT_L8);
    lv_canvas_fill_bg(glyph_canvas, lv_color_black(), LV_OPA_COVER);
    lv_layer_t layer;
    lv_canvas_init_layer(glyph_canvas, &layer);
    lv_draw_label_dsc_t dsc;
    lv_draw_label_dsc_init(&dsc);
    dsc.font = font; dsc.color = lv_color_white();
    for (unsigned i = 0; i < outline_count; ++i) {
        const lv_point_t point = {TEXT_HALO_PAD + outline[i].x, TEXT_HALO_PAD + outline[i].y};
        dsc.opa = outline[i].opacity;
        lv_draw_character(&layer, &dsc, &point, cp);
    }
    lv_canvas_finish_layer(glyph_canvas, &layer);
    text_halo_apply(pixels, width, height, stride);
    shadow_glyph_t *p = &glyph_cache[glyph_count++];
    p->font = font; p->codepoint = cp; p->pixels = pixels;
    p->image = (lv_image_dsc_t){.header = {.magic = LV_IMAGE_HEADER_MAGIC, .cf = LV_COLOR_FORMAT_A8,
        .w = width, .h = height, .stride = stride}, .data_size = bytes, .data = pixels};
    return p;
}

bool text_shadow_prepare_character(const lv_font_t *font, uint32_t cp)
{
    return cp <= 32 || (glyph_cache && shadow_glyph(font, cp, true) != NULL);
}

static bool draw_shadow_glyphs(lv_layer_t *layer, const lv_draw_label_dsc_t *dsc,
                              const char *text, const lv_area_t *bounds, bool prepare, lv_color_t color)
{
    for (uint32_t byte = 0; text[byte];) {
        uint32_t cp = lv_text_encoded_next(text, &byte);
        if (cp >= 0x590 && cp <= 0x8ff) return false;
        if (cp > ' ' && !shadow_glyph(dsc->font, cp, prepare)) return false;
    }
    lv_text_attributes_t attributes = {.max_width = lv_area_get_width(bounds),
        .letter_space = dsc->letter_space, .line_space = dsc->line_space,
        .text_flags = dsc->flag};
    uint32_t byte = 0;
    int y = bounds->y1;
    while (text[byte] && y <= bounds->y2) {
        const uint32_t row = byte;
        const uint32_t length = lv_text_get_next_line(text + row, LV_TEXT_LEN_MAX, dsc->font, NULL, &attributes);
        if (!length) break;
        const uint32_t end = row + length;
        int x = bounds->x1;
        const int row_width = lv_text_get_width(text + row, length, dsc->font, &attributes);
        if (dsc->align == LV_TEXT_ALIGN_CENTER) x += lv_area_get_width(bounds)/2 - row_width/2;
        else if (dsc->align == LV_TEXT_ALIGN_RIGHT) x += lv_area_get_width(bounds) - row_width;
        while (text[byte] && byte < end) {
            const uint32_t cp = lv_text_encoded_next(text, &byte);
            uint32_t peek = byte;
            const uint32_t next = lv_text_encoded_next(text, &peek);
            if (cp > ' ') {
                shadow_glyph_t *p = shadow_glyph(dsc->font, cp, false);
                lv_draw_image_dsc_t image;
                lv_draw_image_dsc_init(&image);
                image.src = &p->image; image.recolor = color; image.recolor_opa = LV_OPA_COVER;
                const lv_area_t area = {x - TEXT_HALO_PAD, y - TEXT_HALO_PAD, x - TEXT_HALO_PAD - 1 + p->image.header.w, y - TEXT_HALO_PAD - 1 + p->image.header.h};
                lv_draw_image(layer, &image, &area);
            }
            int advance = lv_font_get_glyph_width(dsc->font, cp, next);
            if (advance > 0) x += advance + dsc->letter_space;
        }
        y += dsc->font->line_height + dsc->line_space;
    }
    return true;
}

static void describe(lv_obj_t *label, const char *text, unsigned owner, bool wrap,
                      lv_draw_label_dsc_t *dsc, lv_area_t *bounds, int *height)
{
    lv_obj_get_content_coords(label, bounds);
    *height = owner == 3 ? LV_MAX(65, lv_area_get_height(bounds)) : lv_area_get_height(bounds);
    lv_draw_label_dsc_init(dsc);
    lv_obj_init_draw_label_dsc(label, LV_PART_MAIN, dsc);
    dsc->text = text;
    dsc->flag = wrap ? LV_TEXT_FLAG_NONE : LV_TEXT_FLAG_EXPAND;
    lv_bidi_calculate_align(&dsc->align, &dsc->bidi_dir, text);
}

static shadow_t *find_by(lv_obj_t *label, const char *text, unsigned owner, bool wrap, bool raw)
{
    if (!shadows || owner > 3) return NULL;
    lv_draw_label_dsc_t dsc;
    lv_area_t bounds;
    int height;
    describe(label, text, owner, wrap, &dsc, &bounds, &height);
    const unsigned first = owner == 3 ? 3 : owner;
    const unsigned end = owner == 3 ? 8 : owner + 1;
    for (unsigned i = first; i < end; ++i) {
        shadow_t *p = &shadows[i];
        if (p->valid && p->font == dsc.font && p->width == lv_area_get_width(&bounds) &&
            p->height == height && p->wrap == wrap && p->line_space == dsc.line_space &&
            p->letter_space == dsc.letter_space && p->align == dsc.align && p->bidi == dsc.bidi_dir &&
            !strcmp(raw ? p->raw_text : p->text, text)) return p;
    }
    return NULL;
}

static shadow_t *find(lv_obj_t *label, const char *text, unsigned owner, bool wrap)
{
    return find_by(label, text, owner, wrap, false);
}

bool text_shadow_ready(lv_obj_t *label, const char *text, unsigned owner, bool wrap)
{
    return !text[0] || find(label, text, owner, wrap) != NULL;
}

bool text_shadow_prepare(lv_obj_t *label, const char *text, unsigned owner, bool wrap)
{
    if (!shadows || owner > 3 || strlen(text) >= TEXT_CAPACITY) return false;
    if (!text[0]) return true;
    shadow_t *hit = find(label, text, owner, wrap);
    if (hit) { hit->used = ++generation; return true; }
    lv_obj_update_layout(label);
    lv_draw_label_dsc_t dsc;
    lv_area_t bounds;
    int height;
    describe(label, text, owner, wrap, &dsc, &bounds, &height);
    const int width = lv_area_get_width(&bounds);
    if (width <= 0 || height <= 0) return false;
    unsigned selected = owner;
    if (owner == 3) {
        selected = 3;
        for (unsigned i = 3; i < 7; ++i) {
            if (!shadows[i].valid) { selected = i; break; }
            if (shadows[i].used < shadows[selected].used) selected = i;
        }
    }
    shadow_t *p = &shadows[selected];
    const unsigned image_width = width + 2 * TEXT_HALO_PAD, image_height = height + 2 * TEXT_HALO_PAD;
    const unsigned stride = lv_draw_buf_width_to_stride(image_width, LV_COLOR_FORMAT_L8);
    const size_t bytes = stride * image_height;
    lv_image_cache_drop(&p->image); lv_image_header_cache_drop(&p->image);
    p->valid = false;
    if (p->capacity < bytes) {
        free(p->pixels); p->pixels = NULL; p->capacity = 0;
        p->pixels = heap_caps_aligned_alloc(64, bytes, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
        if (!p->pixels) return false;
        p->capacity = bytes;
    }
    lv_canvas_set_buffer(canvas, p->pixels, image_width, image_height, LV_COLOR_FORMAT_L8);
    lv_canvas_fill_bg(canvas, lv_color_black(), LV_OPA_TRANSP);
    lv_layer_t layer;
    lv_canvas_init_layer(canvas, &layer);
    const lv_area_t local = {TEXT_HALO_PAD, TEXT_HALO_PAD, width + TEXT_HALO_PAD - 1, height + TEXT_HALO_PAD - 1};
    dsc.color = lv_color_white();
    if (!draw_shadow_glyphs(&layer, &dsc, text, &local, true, lv_color_white())) {
        for (unsigned i = 0; i < outline_count; ++i) {
            dsc.ofs_x = outline[i].x; dsc.ofs_y = outline[i].y; dsc.opa = outline[i].opacity;
            lv_draw_label(&layer, &dsc, &local);
        }
    }
    lv_canvas_finish_layer(canvas, &layer);
    p->font = dsc.font; p->width = width; p->height = height; p->wrap = wrap;
    p->line_space = dsc.line_space; p->letter_space = dsc.letter_space;
    p->align = dsc.align; p->bidi = dsc.bidi_dir; p->used = ++generation;
    strcpy(p->text, text);
    p->raw_text[0] = 0;
    p->image = (lv_image_dsc_t){.header = {.magic = LV_IMAGE_HEADER_MAGIC, .cf = LV_COLOR_FORMAT_A8,
        .w = image_width, .h = image_height, .stride = stride}, .data_size = bytes, .data = p->pixels};
    alpha_box_t ink;
    p->ink_offset = (lv_point_t){0, 0};
    if (alpha_bounds(p->pixels, image_width, image_height, stride, &ink)) {
        const unsigned pitch = (ink.width + 3) & ~3u;
        for (unsigned y = 0; y < ink.height; ++y) {
            uint8_t *dest = p->pixels + y * pitch;
            memmove(dest, p->pixels + (y + ink.y) * stride + ink.x, ink.width);
            memset(dest + ink.width, 0, pitch - ink.width);
        }
        const size_t packed_bytes = pitch * ink.height;
        uint8_t *packed = heap_caps_realloc(p->pixels, packed_bytes, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
        if (packed) { p->pixels = packed; p->capacity = packed_bytes; }
        p->image.header.w = ink.width; p->image.header.h = ink.height;
        p->image.header.stride = pitch; p->image.data_size = packed_bytes;
        p->image.data = p->pixels; p->ink_offset = (lv_point_t){ink.x, ink.y};
    }
    p->valid = true;
    return true;
}

bool text_shadow_caption_ready(lv_obj_t *label, const char *raw_text)
{
    return !raw_text[0] || find_by(label, raw_text, 3, true, true) != NULL;
}

bool text_shadow_prepare_caption(lv_obj_t *label, const char *raw_text)
{
    if (!shadows || strlen(raw_text) >= TEXT_CAPACITY) return false;
    if (text_shadow_caption_ready(label, raw_text)) return true;
    // DOT mode changes the label's displayed string. Format ahead using the
    // exact prototype dimensions/padding, then cache the text actually drawn.
    lv_obj_set_style_text_font(caption_measure, lv_obj_get_style_text_font(label, 0), 0);
    lv_obj_set_style_text_align(caption_measure, lv_obj_get_style_text_align(label, 0), 0);
    lv_obj_set_style_text_line_space(caption_measure, lv_obj_get_style_text_line_space(label, 0), 0);
    lv_obj_set_style_text_letter_space(caption_measure, lv_obj_get_style_text_letter_space(label, 0), 0);
    lv_obj_set_style_pad_left(caption_measure, lv_obj_get_style_pad_left(label, 0), 0);
    lv_obj_set_style_pad_right(caption_measure, lv_obj_get_style_pad_right(label, 0), 0);
    lv_obj_set_style_pad_top(caption_measure, lv_obj_get_style_pad_top(label, 0), 0);
    lv_obj_set_style_pad_bottom(caption_measure, lv_obj_get_style_pad_bottom(label, 0), 0);
    lv_obj_set_size(caption_measure, lv_obj_get_width(label), lv_obj_get_height(label));
    lv_obj_update_layout(caption_measure);
    lv_label_set_text(caption_measure, raw_text);
    lv_obj_update_layout(caption_measure);
    const char *formatted = lv_label_get_text(caption_measure);
    if (!text_shadow_prepare(label, formatted, 3, true)) return false;
    shadow_t *p = find(label, formatted, 3, true);
    if (p) strcpy(p->raw_text, raw_text);
    return p != NULL;
}

void text_shadow_stats(unsigned *hits, unsigned *misses, unsigned *bytes)
{
    *hits = atomic_load(&cache_hits); *misses = atomic_load(&cache_misses); *bytes = 0;
    if (shadows) for (unsigned i = 0; i < 7; ++i) *bytes += shadows[i].capacity;
}

bool text_shadow_draw(lv_obj_t *label, lv_layer_t *layer, const char *text, unsigned owner, bool wrap)
{
    shadow_t *p = find(label, text, owner, wrap);
    if (!p) {
        lv_draw_label_dsc_t dsc;
        lv_area_t bounds, clip;
        int height;
        describe(label, text, owner, wrap, &dsc, &bounds, &height);
        lv_area_t halo_bounds = bounds;
        lv_area_increase(&halo_bounds, TEXT_HALO_PAD, TEXT_HALO_PAD);
        if (!lv_area_intersect(&clip, &halo_bounds, &layer->_clip_area)) return true;
        const lv_area_t original = layer->_clip_area;
        layer->_clip_area = clip;
        const bool ready = draw_shadow_glyphs(layer, &dsc, text, &bounds, false, lv_color_black());
        layer->_clip_area = original;
        if (ready) { atomic_fetch_add(&cache_hits, 1); return true; }
        atomic_fetch_add(&cache_misses, 1);
        return false;
    }
    atomic_fetch_add(&cache_hits, 1);
    p->used = ++generation;
    lv_area_t bounds, clip;
    lv_obj_get_content_coords(label, &bounds);
    lv_area_t halo_bounds = bounds;
        lv_area_increase(&halo_bounds, TEXT_HALO_PAD, TEXT_HALO_PAD);
        if (!lv_area_intersect(&clip, &halo_bounds, &layer->_clip_area)) return true;
    const lv_area_t original = layer->_clip_area;
    layer->_clip_area = clip;
    lv_draw_image_dsc_t image;
    lv_draw_image_dsc_init(&image);
    image.src = &p->image; image.recolor = lv_color_black(); image.recolor_opa = LV_OPA_COVER;
    const int x = bounds.x1 - TEXT_HALO_PAD + p->ink_offset.x;
    const int y = bounds.y1 - TEXT_HALO_PAD + p->ink_offset.y;
    const lv_area_t area = {x, y, x - 1 + p->image.header.w, y - 1 + p->image.header.h};
    lv_draw_image(layer, &image, &area);
    layer->_clip_area = original;
    return true;
}
