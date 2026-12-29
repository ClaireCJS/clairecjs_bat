#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "esp_err.h"

enum { SCREEN_WIDTH = 1024, SCREEN_HEIGHT = 600 };

typedef struct { uint32_t frames, underruns, max_frame_us, last_frame_us, first_underrun_ms, last_eof, expected_eof; } display_scanout_stats_t;
void display_board_scanout_stats(display_scanout_stats_t *stats);

esp_err_t display_board_start(bool upside_down);
esp_err_t display_board_enable_backlight(void);
void display_board_start_recovery(void);
void display_board_resync(void);
void display_board_full_speed(void);
void display_board_boot_log(void);
const char *display_board_boot_reason(void);
unsigned display_board_boot_count(void);
void display_board_reboot(const char *reason) __attribute__((noreturn));
bool display_board_copy_frame(uint8_t *pixels);
typedef esp_err_t (*display_frame_reader_t)(const uint8_t *pixels, size_t stride, void *context);
esp_err_t display_board_read_frame(display_frame_reader_t reader, void *context);
void display_capture_start(void);
