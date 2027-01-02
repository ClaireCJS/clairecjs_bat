#pragma once
#include <stdbool.h>
#include <stdint.h>
/* Expand tightly packed RGB565 in place, into a sufficiently large buffer. */
bool art_scale_expand_565(uint16_t *pixels, unsigned source_width, unsigned source_height,
                          unsigned width, unsigned height, unsigned stride_pixels);
