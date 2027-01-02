#pragma once

#include <stdbool.h>
#include "cJSON.h"
#include "player.h"

bool song_cache_store(int visit, const cJSON *timeline);
bool song_cache_at(int visit, double position, player_frame_t *frame);
unsigned song_cache_count(int visit);
uint32_t song_cache_character(int visit, unsigned index);
