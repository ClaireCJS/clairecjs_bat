#include "player_clock.h"
#include <math.h>

static double bounded_correction(double value, double limit)
{
    return fmax(-limit, fmin(limit, value));
}

void player_clock_update(player_clock_t *clock, player_frame_t *frame)
{
    if (frame->state != TRACK_ACTIVE) { clock->valid = false; return; }
    const double elapsed = (frame->received_us - clock->received_us) / 1000000.0;
    const double source_elapsed = frame->source_epoch - clock->source_epoch;
    const double source_jump = frame->source_position -
        (clock->source_position + clock->speed * source_elapsed);
    const bool continuous = clock->valid && frame->track_visit == clock->visit &&
        frame->movie == clock->movie && frame->speed == clock->speed && frame->speed > 0 &&
        elapsed > 0 && source_elapsed >= 0 && frame->source_epoch > 0 && fabs(source_jump) < .15;
    if (continuous) {
        // HTTP arrival jitter must not jump the entire cue clock across a boundary.
        // Source-clock discontinuities still snap immediately for seeks and pauses.
        const double predicted = clock->position + clock->speed * elapsed;
        const double media = clock->media_position + clock->speed * elapsed;
        const double limit = .01 * elapsed * frame->speed;
        frame->position = predicted + bounded_correction(frame->position - predicted, limit);
        frame->media_position = media + bounded_correction(frame->media_position - media, limit);
    }
    *clock = (player_clock_t){.valid = true, .movie = frame->movie, .visit = frame->track_visit,
        .received_us = frame->received_us, .position = frame->position,
        .media_position = frame->media_position, .speed = frame->speed,
        .source_position = frame->source_position, .source_epoch = frame->source_epoch};
}
