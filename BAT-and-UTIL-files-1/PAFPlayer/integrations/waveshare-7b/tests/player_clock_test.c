#include <assert.h>
#include <math.h>
#include <stdio.h>
#include "player_clock.h"

int main(void)
{
    player_clock_t clock = {0};
    player_frame_t frame = {.state = TRACK_ACTIVE, .track_visit = 1, .speed = 1,
        .source_epoch = 1000, .received_us = 1000000};
    player_clock_update(&clock, &frame);
    double previous = frame.position;
    for (unsigned i = 1; i <= 100; ++i) {
        const double position = i * .3;
        frame.source_epoch = 1000 + position;
        frame.source_position = position;
        frame.received_us = 1000000 + i * 300000;
        frame.position = frame.media_position = position + (i & 1 ? .12 : -.12);
        player_clock_update(&clock, &frame);
        assert(frame.position > previous);
        assert(fabs(frame.position - position) <= .004);
        previous = frame.position;
    }
    frame.received_us += 300000; frame.source_epoch += .3;
    frame.source_position = frame.position = frame.media_position = 10;
    player_clock_update(&clock, &frame);
    assert(frame.position == 10); // Real backwards seek, not HTTP jitter.
    frame.speed = 0; frame.position = frame.source_position = 10.1;
    frame.received_us += 300000; frame.source_epoch += .3;
    player_clock_update(&clock, &frame);
    assert(frame.position == 10.1);
    frame.track_visit = 2; frame.position = frame.source_position = 0; frame.speed = 1;
    frame.received_us += 300000; frame.source_epoch += .3;
    player_clock_update(&clock, &frame);
    assert(frame.position == 0);
    puts("HTTP jitter continuity, immediate seek, pause and track reset passed.");
}
