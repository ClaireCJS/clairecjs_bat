#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <string.h>
#include "player.h"

int main(void)
{
    player_frame_t frame;
    const char *status = "{\"playing\":true,\"paused\":false,\"track_visit\":100,\"position_seconds\":20,\"lyric_position_seconds\":20,\"lyric_clock_epoch\":1000,\"lyric_timeline\":[[0,\"first\"],[22,\"second\"],[25,\"third\"],[30,\"fourth\"]]}";
    assert(player_parse_status(status, 0, 1005, &frame));
    assert(fabs(frame.position - 25) < .0001);
    assert(!strcmp(frame.lyric, "third"));
    assert(fabs(player_advance_lyrics(&frame, 6) - 31) < .0001);
    assert(!strcmp(frame.lyric, "fourth"));
    assert(player_parse_status("{\"playing\":true,\"paused\":true,\"track_visit\":101,\"lyric_position_seconds\":20,\"lyric_clock_epoch\":1000}", 0, 1005, &frame));
    assert(frame.position == 20 && frame.speed == 0);
    assert(player_parse_status(status, 0, 1001, &frame));
    assert(frame.position == 21);
    assert(!strcmp(frame.lyric, "first"));
    puts("Stale sample extrapolation, pause, backward seek and cached local advance passed.");
    return 0;
}
