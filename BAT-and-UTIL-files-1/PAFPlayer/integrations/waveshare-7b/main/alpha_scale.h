#pragma once
#include <stdbool.h>
#include <stdint.h>
typedef struct { int x, y; unsigned width, height; } alpha_box_t;
bool alpha_bounds(const uint8_t *pixels, unsigned width, unsigned height, unsigned stride, alpha_box_t *box);
alpha_box_t alpha_scaled_box(const uint8_t *pixels, unsigned width, unsigned height, unsigned stride,
                              int origin_x, int origin_y, unsigned scale);
void alpha_scale_into(const uint8_t *source, unsigned width, unsigned height, unsigned stride,
                       int origin_x, int origin_y, unsigned scale, alpha_box_t box,
                       uint8_t *output, unsigned output_stride);
