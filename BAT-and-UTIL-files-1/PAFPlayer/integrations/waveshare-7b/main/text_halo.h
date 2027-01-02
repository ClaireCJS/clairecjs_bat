#pragma once
#include <stdbool.h>
#include <stdint.h>
enum { TEXT_HALO_PAD = 10 };
/* Expand a cached glyph outline into a soft, letter-shaped alpha halo. */
bool text_halo_apply(uint8_t *alpha, unsigned width, unsigned height, unsigned stride);
