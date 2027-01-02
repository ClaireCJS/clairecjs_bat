#pragma once
#include <stdbool.h>
#include "player.h"
#include "lvgl.h"

typedef struct {
    lv_point_t pos;
    uint32_t codepoint;
    unsigned advance, start;
    void *prepared;
} lyric_glyph_t;

typedef struct {
    bool valid;
    unsigned last_used;
    int available_width, available_height, max_scale, spacing, extra_height;
    int width, height, scale;
    unsigned count, sweep;
    char text[TEXT_CAPACITY];
    lyric_glyph_t glyphs[TEXT_CAPACITY];
} lyric_layout_t;

bool lyric_layout_init(lv_obj_t *screen);
unsigned lyric_layout_self_test(void);
bool lyric_layout_ready(unsigned slot, const char *text, int width, int height,
                        int max_scale, int spacing, int extra_height);
const lyric_layout_t *lyric_layout_prepare(unsigned slot, const char *text, int width,
                        int height, int max_scale, int spacing, int extra_height);
