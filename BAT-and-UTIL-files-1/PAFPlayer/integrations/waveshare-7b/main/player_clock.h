#pragma once
#include "player.h"

typedef struct {
    bool valid, movie;
    int visit;
    int64_t received_us;
    double position, media_position, speed, source_position, source_epoch;
} player_clock_t;

void player_clock_update(player_clock_t *clock, player_frame_t *frame);
