#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "esp_err.h"

enum { SCREEN_WIDTH = 1024, SCREEN_HEIGHT = 600 };

esp_err_t display_board_start(bool upside_down);
esp_err_t display_board_enable_backlight(void);
void display_board_start_recovery(void);
bool display_board_copy_frame(uint8_t *pixels);
typedef esp_err_t (*display_frame_reader_t)(const uint8_t *pixels, size_t stride, void *context);
esp_err_t display_board_read_frame(display_frame_reader_t reader, void *context);
void display_capture_start(void);
