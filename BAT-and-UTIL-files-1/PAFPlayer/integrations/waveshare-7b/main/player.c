#include "player.h"
#include "song_cache.h"
#include <stdatomic.h>

static atomic_int presented_visit;
void player_display_presented(int visit) { atomic_store(&presented_visit, visit); }
bool player_display_is_presented(int visit) { return visit != 0 && atomic_load(&presented_visit) == visit; }

#include <ctype.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "cJSON.h"
#include "esp_heap_caps.h"

static void *status_json_alloc(size_t size)
{
    return heap_caps_malloc(size, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
}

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
        out->band_title_bytes = strlen(artist_text);
    } else {
        copy_display_text(out->title, sizeof(out->title), *song_text ? song_text : artist_text);
    }
    if (!*out->title) {
        strcpy(out->title, "Unknown track");
    }
    copy_display_text(out->album, sizeof(out->album), get_text(metadata, "Album"));
    const cJSON *year_value = cJSON_GetObjectItemCaseSensitive(metadata, "Year");
    const char *year_text = get_text(metadata, "Year");
    if (!*year_text) year_text = get_text(metadata, "Date");
    unsigned year = 0;
    if (cJSON_IsNumber(year_value) && year_value->valuedouble >= 1000 &&
        year_value->valuedouble <= 9999 && year_value->valuedouble == year_value->valueint) {
        year = year_value->valueint;
    } else if (strlen(year_text) >= 4 &&
               isdigit((unsigned char)year_text[0]) && isdigit((unsigned char)year_text[1]) &&
               isdigit((unsigned char)year_text[2]) && isdigit((unsigned char)year_text[3]) &&
               !isdigit((unsigned char)year_text[4])) {
        for (unsigned i = 0; i < 4; ++i) year = year * 10 + (unsigned)(year_text[i] - '0');
    }
    const size_t length = strlen(out->album);
    if (length && year >= 1000 && year <= 9999) {
        const char suffix[] = {' ', '(', '0' + year / 1000, '0' + year / 100 % 10,
                               '0' + year / 10 % 10, '0' + year % 10, ')', '\0'};
        const size_t suffix_length = sizeof(suffix) - 1;
        if (length < suffix_length || strcmp(out->album + length - suffix_length, suffix) != 0) {
            const size_t limit = sizeof(out->album) - suffix_length - 1;
            size_t end = length < limit ? length : limit;
            while (end && is_continuation(out->album[end])) --end;
            memcpy(out->album + end, suffix, suffix_length + 1);
        }
    }
}

bool player_parse_status(const char *json, double transit_seconds, double server_time, player_frame_t *out)
{
    // Only the playback worker parses JSON. Keep whole-song JSON nodes out of
    // the internal DMA/Wi-Fi heap, including small cJSON allocations.
    static bool json_hooks_ready;
    if (!json_hooks_ready) {
        cJSON_Hooks hooks = {.malloc_fn = status_json_alloc, .free_fn = free};
        cJSON_InitHooks(&hooks);
        json_hooks_ready = true;
    }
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
    out->reverse_emoji = cJSON_IsTrue(cJSON_GetObjectItemCaseSensitive(root, "waveshare_reverse_emoji"));
    out->art_generation = (int)get_number(root, "art_generation", 0.0);
    out->art_count = (int)get_number(root, "art_count", 0.0);
    out->track_visit = (int)get_number(root, "track_visit", 0.0);
    out->movie = strcmp(get_text(root, "source"), "vlc_subtitles") == 0;
    const char *path = get_text(cJSON_GetObjectItemCaseSensitive(root, "track"), "path");
    if (*path) {
        out->art_key = UINT32_C(2166136261);
        for (const unsigned char *p = (const unsigned char *)path; *p; ++p) {
            out->art_key = (out->art_key ^ *p) * UINT32_C(16777619);
        }
    }
    read_track(root, out);

    out->speed = cJSON_IsTrue(playing) && !cJSON_IsTrue(paused)
        ? fmax(0.0, get_number(root, "speed", 1.0)) : 0.0;
    const double clock = get_number(root, "lyric_clock_epoch", server_time);
    out->source_epoch = clock;
    out->lyric_advance_seconds = fmin(.5, fmax(0., get_number(root, "waveshare_lyric_advance_ms", 0.) / 1000.));
    out->source_position = get_number(root, "lyric_position_seconds",
        get_number(root, "position_seconds", 0.0)) + get_number(root, "karaoke_offset_seconds", 0.0);
    const double sample_age = server_time > 0.0 && clock > 0.0
        ? fmin(120.0, fmax(0.0, server_time - clock)) : 0.0; // A cached sample can be older than two seconds.
    const double advance = out->speed * (sample_age + fmin(0.25, fmax(0.0, transit_seconds)));
    const double media_clock = get_number(root, "position_seconds",
        get_number(root, "lyric_position_seconds", 0.0));
    out->media_position = fmax(0.0, media_clock + advance);
    out->duration = get_number(root, "duration_seconds", 0.0);
    out->position = fmax(0.0, get_number(root, "lyric_position_seconds", media_clock)
        + get_number(root, "karaoke_offset_seconds", 0.0) + advance);

    const cJSON *timeline = cJSON_GetObjectItemCaseSensitive(root, "lyric_timeline");
    song_cache_store(out->track_visit, timeline);
    if (cJSON_IsArray(timeline) && cJSON_GetArraySize(timeline)) {
        out->timed_text = true;
        const cJSON *cue;
        size_t used = 0;
        cJSON_ArrayForEach(cue, timeline) {
            const cJSON *time = cJSON_GetArrayItem(cue, 0);
            const cJSON *text = cJSON_GetArrayItem(cue, 1);
            if (!cJSON_IsNumber(time) || !isfinite(time->valuedouble) || !cJSON_IsString(text)) continue;
            if (time->valuedouble > out->position) {
                if (!out->future_count) out->cue_end = time->valuedouble;
                size_t length = strlen(text->valuestring) + 1;
                if (out->future_count == 32 || length > sizeof(out->future_text) - used) break;
                unsigned index = out->future_count++;
                out->future_time[index] = time->valuedouble;
                out->future_offset[index] = used;
                memcpy(out->future_text + used, text->valuestring, length);
                used += length;
                continue;
            }
            out->cue_start = time->valuedouble;
            if (*out->lyric) strcpy(out->previous_lyric, out->lyric);
            copy_display_text(out->lyric, sizeof(out->lyric), text->valuestring);
        }
        if (out->cue_end <= out->cue_start) out->cue_end = out->cue_start + 4.0;
    } else {
        copy_display_text(out->lyric, sizeof(out->lyric), get_text(root, "lyric"));
    }
    cJSON_Delete(root);
    return true;
}

double player_advance_lyrics(player_frame_t *frame, double elapsed)
{
    const double position = frame->position + frame->speed * (fmax(0.0, elapsed) + frame->lyric_advance_seconds);
    if (frame->state == TRACK_ACTIVE && song_cache_at(frame->track_visit, position, frame)) return position;
    while (frame->future_index < frame->future_count &&
           frame->future_time[frame->future_index] <= position) {
        const unsigned index = frame->future_index++;
        frame->cue_start = frame->future_time[index];
        frame->cue_end = frame->future_index < frame->future_count
            ? frame->future_time[frame->future_index] : frame->cue_start + 4.0;
        if (*frame->lyric) strcpy(frame->previous_lyric, frame->lyric);
        copy_display_text(frame->lyric, sizeof(frame->lyric),
                          frame->future_text + frame->future_offset[index]);
    }
    return position;
}

const char *player_next_lyric(const player_frame_t *frame)
{
    if (frame->state != TRACK_ACTIVE) return "";
    for (unsigned index = frame->future_index; index < frame->future_count; ++index) {
        const char *text = frame->future_text + frame->future_offset[index];
        while (isspace((unsigned char)*text)) ++text;
        if (*text) return text;
    }
    return "";
}

const char *player_lyric_preview(const player_frame_t *frame, double position)
{
    if (frame->state != TRACK_ACTIVE) return "";
    for (unsigned index = frame->future_index; index < frame->future_count; ++index) {
        const double until = frame->future_time[index] - position;
        if (until > 12.0 * (frame->speed > 0.0 ? frame->speed : 1.0)) break;
        const char *text = frame->future_text + frame->future_offset[index];
        while (isspace((unsigned char)*text)) ++text;
        if (*text) return text;
    }
    return "";
}

const char *player_caption(const player_frame_t *frame, double position)
{
    if (*frame->lyric) return frame->lyric;
    if (!frame->movie) return "";
    if (frame->movie && frame->timed_text && position - frame->cue_start < 10.0) return "";
    return frame->title;
}

double player_media_fraction(const player_frame_t *frame, double elapsed)
{
    if (frame->state != TRACK_ACTIVE || frame->duration <= 0.0) return 0.0;
    const double position = frame->media_position + frame->speed * fmax(0.0, elapsed);
    return fmin(1.0, fmax(0.0, position / frame->duration));
}

size_t player_highlight_bytes(const player_frame_t *frame, double elapsed)
{
    if (frame->cue_end <= frame->cue_start) return strlen(frame->lyric);
    const double position = frame->position + frame->speed * (fmax(0, elapsed) + frame->lyric_advance_seconds);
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
