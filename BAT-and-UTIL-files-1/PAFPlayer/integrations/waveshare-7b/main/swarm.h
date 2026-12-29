#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>
#include "esp_err.h"

esp_err_t swarm_start(uint32_t group);
void swarm_touch(void);
void swarm_online(bool online);
uint32_t swarm_remote_leader(void);
void swarm_publish(const char *path, const void *data, size_t size,
                   double server_time, unsigned local_clock);
bool swarm_publish_owned(const char *path, uint8_t **data, size_t size,
                         double server_time, unsigned local_clock);
void swarm_clear_art(void);
bool swarm_is_leader(void);
void swarm_update_request(const char *digest);
bool swarm_update_from(const char *digest, uint32_t host, unsigned port);
void swarm_apply_requested_update(void);
void swarm_confirm_boot(void);
void swarm_arm_snapshot(void);

enum { HEADER_BAND, HEADER_TRACK, HEADER_ALBUM, HEADER_CLOCK, HEADER_COLOR_COUNT };
typedef struct {
    uint64_t revision;
    uint64_t author;
    uint32_t colors[HEADER_COLOR_COUNT];
} swarm_header_theme_t;

void swarm_header_seen(const swarm_header_theme_t *theme);
bool swarm_header_publish(const uint32_t colors[HEADER_COLOR_COUNT], swarm_header_theme_t *published);
bool swarm_header_receive(swarm_header_theme_t *theme);
