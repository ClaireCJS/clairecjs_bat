#pragma once
#include "lvgl.h"
#include <stdbool.h>
#include <stdint.h>

typedef struct { int8_t x, y; lv_opa_t opacity; } text_shadow_offset_t;
bool text_shadow_init(lv_obj_t *screen, const text_shadow_offset_t *offsets, unsigned count);
bool text_shadow_ready(lv_obj_t *label, const char *text, unsigned owner, bool wrap);
bool text_shadow_prepare(lv_obj_t *label, const char *text, unsigned owner, bool wrap);
bool text_shadow_prepare_character(const lv_font_t *font, uint32_t cp);
bool text_shadow_caption_ready(lv_obj_t *label, const char *raw_text);
bool text_shadow_prepare_caption(lv_obj_t *label, const char *raw_text);
void text_shadow_stats(unsigned *hits, unsigned *misses, unsigned *bytes);
bool text_shadow_draw(lv_obj_t *label, lv_layer_t *layer, const char *text, unsigned owner, bool wrap);
