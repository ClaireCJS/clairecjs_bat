
#include "player.h"
#include <assert.h>
#include <math.h>
#include <string.h>
#include <stdio.h>
int main(void) {
    player_frame_t f;
    const char *json="{\"playing\":true,\"paused\":false,\"source\":\"vlc_subtitles\",\"metadata\":{\"Song\":\"Movie\"},\"track\":{\"path\":\"test\"},\"position_seconds\":3.5,\"duration_seconds\":20,\"lyric_timeline\":[[2,\"Caption\"],[3,\"\"],[18,\"Next\"]]}";
    assert(player_parse_status(json,0,0,&f));
    assert(f.art_key==0xafd071e5u);
    assert(fabs(player_media_fraction(&f,0.5)-0.2)<1e-8);
    assert(!*player_caption(&f,12.999));
    assert(!strcmp(player_caption(&f,13),"Movie"));
    assert(!strcmp(player_next_lyric(&f),"Next"));
    player_advance_lyrics(&f,14.6);
    assert(!strcmp(player_caption(&f,18.1),"Next"));
    assert(player_media_fraction(&f,50)==1);
    assert(player_parse_status("{\"playing\":false,\"paused\":true,\"position_seconds\":7,\"duration_seconds\":10}",0,0,&f));
    assert(fabs(player_media_fraction(&f,55)-0.7)<1e-8);
    puts("Movie gap threshold, playback clock, pause, cue transition and artwork key passed.");
}