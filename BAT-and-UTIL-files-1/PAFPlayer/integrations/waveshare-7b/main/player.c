#include "player.h"

#include <ctype.h>
#include <math.h>
#include <stdio.h>
#include <string.h>

#include "cJSON.h"

static const char *string_value(const cJSON *value)
{
    return cJSON_IsString(value) ? value->valuestring : "";
}

static const char *get_text(const cJSON *object, const char *key)
{
    const char *text = string_value(cJSON_GetObjectItemCaseSensitive(object, key));
    while (*text && isspace((unsigned char)*text)) {
        ++text;
    }
    return text;
}

static double get_number(const cJSON *object, const char *key, double fallback)
{
    const cJSON *value = cJSON_GetObjectItemCaseSensitive(object, key);
    return cJSON_IsNumber(value) && isfinite(value->valuedouble) ? value->valuedouble : fallback;
}

static bool is_continuation(char character)
{
    return ((unsigned char)character & 0xc0) == 0x80;
}

static void copy_display_text(char *out, size_t capacity, const char *text)
{
    while (*text && isspace((unsigned char)*text)) {
        ++text;
    }
    size_t length = strlen(text);
    if (length >= capacity) {
        length = capacity - 1;
        while (length && is_continuation(text[length])) {
            --length;
        }
    }
    while (length && isspace((unsigned char)text[length - 1])) {
        --length;
    }
    memcpy(out, text, length);
    out[length] = '\0';
}

static void read_track(const cJSON *root, player_frame_t *out)
{
    const cJSON *metadata = cJSON_GetObjectItemCaseSensitive(root, "metadata");
    const cJSON *track = cJSON_GetObjectItemCaseSensitive(root, "track");
    const char *artist = get_text(metadata, "Act");
    const char *song = get_text(metadata, "Song");
    if (!*artist) artist = get_text(metadata, "Artist");
    if (!*song) song = get_text(metadata, "Title");
    if (!*song) song = get_text(track, "filename");

    char artist_text[TEXT_CAPACITY / 2 - 2];
    char song_text[TEXT_CAPACITY / 2 - 2];
    copy_display_text(artist_text, sizeof(artist_text), artist);
    copy_display_text(song_text, sizeof(song_text), song);
    if (*artist_text && *song_text) {
        snprintf(out->title, sizeof(out->title), "%s - %s", artist_text, song_text);
    } else {
        copy_display_text(out->title, sizeof(out->title), *song_text ? song_text : artist_text);
    }
    if (!*out->title) {
        strcpy(out->title, "Unknown track");
    }
    copy_display_text(out->album, sizeof(out->album), get_text(metadata, "Album"));
}

bool player_parse_status(const char *json, double transit_seconds, double server_time, player_frame_t *out)
{
    cJSON *root = cJSON_ParseWithOpts(json, NULL, true);
    const cJSON *playing = cJSON_GetObjectItemCaseSensitive(root, "playing");
    const cJSON *paused = cJSON_GetObjectItemCaseSensitive(root, "paused");
    if (!cJSON_IsBool(playing) || !cJSON_IsBool(paused)) {
        cJSON_Delete(root);
        return false;
    }

    memset(out, 0, sizeof(*out));
    out->state = PLAYER_IDLE;
    if (!cJSON_IsTrue(playing) && !cJSON_IsTrue(paused)) {
        cJSON_Delete(root);
        return true;
    }
    out->state = TRACK_ACTIVE;
    out->art_generation = (int)get_number(root, "art_generation", 0.0);
    out->art_count = (int)get_number(root, "art_count", 0.0);
    out->track_visit = (int)get_number(root, "track_visit", 0.0);
    read_track(root, out);

    out->speed = cJSON_IsTrue(playing) && !cJSON_IsTrue(paused)
        ? fmax(0.0, get_number(root, "speed", 1.0)) : 0.0;
    const double clock = get_number(root, "lyric_clock_epoch", server_time);
    const double sample_age = server_time > 0.0 && clock > 0.0
        ? fmin(2.0, fmax(0.0, server_time - clock)) : 0.0;
    out->position = fmax(0.0, get_number(root, "lyric_position_seconds",
        get_number(root, "position_seconds", 0.0)) + get_number(root, "karaoke_offset_seconds", 0.0)
        + out->speed * (sample_age + fmin(0.25, fmax(0.0, transit_seconds))));

    const cJSON *timeline = cJSON_GetObjectItemCaseSensitive(root, "lyric_timeline");
    if (cJSON_IsArray(timeline) && cJSON_GetArraySize(timeline)) {
        const cJSON *cue;
        cJSON_ArrayForEach(cue, timeline) {
            const cJSON *time = cJSON_GetArrayItem(cue, 0);
            const cJSON *text = cJSON_GetArrayItem(cue, 1);
            if (!cJSON_IsNumber(time) || !isfinite(time->valuedouble) || !cJSON_IsString(text)) continue;
            if (time->valuedouble > out->position) {
                out->cue_end = time->valuedouble;
                break;
            }
            out->cue_start = time->valuedouble;
            copy_display_text(out->lyric, sizeof(out->lyric), text->valuestring);
        }
        if (out->cue_end <= out->cue_start) out->cue_end = out->cue_start + 4.0;
    } else {
        copy_display_text(out->lyric, sizeof(out->lyric), get_text(root, "lyric"));
    }
    cJSON_Delete(root);
    return true;
}

size_t player_highlight_bytes(const player_frame_t *frame, double elapsed)
{
    if (frame->cue_end <= frame->cue_start) return strlen(frame->lyric);
    const double position = frame->position + frame->speed * fmin(2.0, fmax(0, elapsed));
    const double fraction = fmin(1.0, fmax(0.0,
        (position - frame->cue_start) / (frame->cue_end - frame->cue_start)));
    // The source supplies cue timings. Like the raw SRT preview, advance across
    // the characters within the cue rather than guessing individual word times.
    size_t characters = 0;
    for (const char *cursor = frame->lyric; *cursor; ++cursor) {
        if (!is_continuation(*cursor)) ++characters;
    }
    const size_t complete = (size_t)(fraction * characters);
    size_t offset = 0;
    for (size_t i = 0; i < complete && frame->lyric[offset]; ++i) {
        do { ++offset; } while (is_continuation(frame->lyric[offset]));
    }
    return offset;
}
