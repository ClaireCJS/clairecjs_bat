#pragma once

#include <stdbool.h>
#include <stddef.h>
#include <stdint.h>

enum { TEXT_CAPACITY = 768, ART_SIZE = 296 };

typedef enum { NEED_WIFI, CONNECTING_WIFI, WAITING_FOR_PLAYER, PLAYER_IDLE, TRACK_ACTIVE } player_state_t;

typedef struct {
    player_state_t state;
    int art_generation;
    int art_count;
    int track_visit;
    uint32_t art_key;
    unsigned local_clock_plus_one;
    unsigned retry_count;
    int64_t received_us;
    double position;
    double source_position, source_epoch;
    double media_position, duration;
    double speed;
    double lyric_advance_seconds;
    bool reverse_emoji, movie, timed_text;
    double cue_start;
    double cue_end;
    unsigned future_count, future_index;
    double future_time[32];
    uint16_t future_offset[32];
    char future_text[3072];
    char title[TEXT_CAPACITY];
    uint16_t band_title_bytes;
    char album[256];
    char lyric[TEXT_CAPACITY];
    char previous_lyric[TEXT_CAPACITY];
} player_frame_t;

typedef struct {
    int generation;
    int track_visit;
    bool prefetched;
    uint16_t width;
    uint16_t height;
    uint16_t stride;
    uint8_t *pixels;
} album_art_t;

bool player_parse_status(const char *json, double transit_seconds, double server_time, player_frame_t *out);
double player_advance_lyrics(player_frame_t *frame, double elapsed);
const char *player_next_lyric(const player_frame_t *frame);
const char *player_lyric_preview(const player_frame_t *frame, double position);
const char *player_caption(const player_frame_t *frame, double position);
double player_media_fraction(const player_frame_t *frame, double elapsed);
size_t player_highlight_bytes(const player_frame_t *frame, double elapsed);
void player_display_presented(int visit);
bool player_display_is_presented(int visit);
bool album_art_buffers_init(void);
void album_art_release(uint8_t *pixels);
bool album_art_decode(const uint8_t *data, size_t size, album_art_t *art);
