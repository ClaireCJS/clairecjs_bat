#pragma once

#include "esp_err.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include <stdbool.h>
#include <stdint.h>

enum { FRAME_EMOJI_SIZE = 18, FRAME_EMOJI_COUNT = 25 };
const uint8_t *player_emoji_atlas(void);

bool player_send_action(const char *action);
bool player_request_firmware_update(void);
void player_touch_activity(void);

esp_err_t player_network_start(const char *ssid, const char *password, const char *host,
                               QueueHandle_t frames, QueueHandle_t artwork);
