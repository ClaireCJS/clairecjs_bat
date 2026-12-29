#include "song_cache.h"

#include <math.h>
#include <stdlib.h>
#include <string.h>
#include "esp_heap_caps.h"
#include "freertos/FreeRTOS.h"
#include "freertos/semphr.h"

typedef struct { double time; unsigned offset; } cue_t;
static SemaphoreHandle_t lock;
static cue_t *cues;
static char *text;
static unsigned cue_count;
static int cached_visit;
static uint32_t cached_hash;
static uint32_t characters[1024];
static unsigned character_count;

static void copy_text(char *to, size_t capacity, const char *from)
{
    size_t size = strlen(from);
    if (size >= capacity) {
        size = capacity - 1;
        while (size && ((unsigned char)from[size] & 0xc0) == 0x80) --size;
    }
    memcpy(to, from, size);
    to[size] = 0;
}

bool song_cache_store(int visit, const cJSON *timeline)
{
    if (!lock) lock = xSemaphoreCreateMutex();
    if (!lock || !cJSON_IsArray(timeline)) return false;
    size_t bytes = 0;
    unsigned count = 0;
    uint32_t hash = 2166136261u;
    double previous = -INFINITY;
    const cJSON *cue;
    cJSON_ArrayForEach(cue, timeline) {
        const cJSON *when = cJSON_GetArrayItem(cue, 0);
        const cJSON *line = cJSON_GetArrayItem(cue, 1);
        if (!cJSON_IsNumber(when) || !isfinite(when->valuedouble) || !cJSON_IsString(line) ||
            when->valuedouble < previous) return false;
        previous = when->valuedouble;
        const size_t length = strlen(line->valuestring) + 1;
        if (length > 256 * 1024 - bytes || count >= 8192) return false;
        bytes += length;
        ++count;
        const unsigned char *raw = (const unsigned char *)&when->valuedouble;
        for (unsigned i = 0; i < sizeof(double); ++i) hash = (hash ^ raw[i]) * 16777619u;
        for (const unsigned char *p = (const unsigned char *)line->valuestring; *p; ++p) {
            hash = (hash ^ *p) * 16777619u;
        }
        hash = (hash ^ 0) * 16777619u;
    }
    if (!count) return false;
    xSemaphoreTake(lock, portMAX_DELAY);
    const bool same = visit == cached_visit && count == cue_count && hash == cached_hash;
    xSemaphoreGive(lock);
    if (same) return true;
    cue_t *new_cues = heap_caps_malloc(count * sizeof(*new_cues), MALLOC_CAP_SPIRAM);
    char *new_text = heap_caps_malloc(bytes, MALLOC_CAP_SPIRAM);
    if (!new_cues || !new_text) {
        free(new_cues);
        free(new_text);
        return false;
    }
    unsigned i = 0;
    size_t used = 0;
    cJSON_ArrayForEach(cue, timeline) {
        const cJSON *when = cJSON_GetArrayItem(cue, 0);
        const char *line = cJSON_GetArrayItem(cue, 1)->valuestring;
        const size_t length = strlen(line) + 1;
        new_cues[i++] = (cue_t){when->valuedouble, used};
        memcpy(new_text + used, line, length);
        used += length;
    }
    xSemaphoreTake(lock, portMAX_DELAY);
    free(cues);
    free(text);
    cues = new_cues;
    text = new_text;
    cue_count = count;
    cached_visit = visit;
    cached_hash = hash;
    character_count = 0;
    for (size_t p = 0; p < bytes;) {
        const unsigned char c = (unsigned char)new_text[p++];
        uint32_t cp = c;
        unsigned continuation = 0;
        if ((c & 0xe0) == 0xc0) { cp = c & 31; continuation = 1; }
        else if ((c & 0xf0) == 0xe0) { cp = c & 15; continuation = 2; }
        else if ((c & 0xf8) == 0xf0) { cp = c & 7; continuation = 3; }
        while (continuation && p < bytes && ((unsigned char)new_text[p] & 0xc0) == 0x80) {
            cp = (cp << 6) | ((unsigned char)new_text[p++] & 63);
            --continuation;
        }
        if (cp <= ' ' || continuation) continue;
        if (cp == 0x2018 || cp == 0x2019) cp = '\'';
        unsigned i = 0;
        while (i < character_count && characters[i] != cp) ++i;
        if (i == character_count && character_count < 1024) characters[character_count++] = cp;
    }
    xSemaphoreGive(lock);
    return true;
}

bool song_cache_at(int visit, double position, player_frame_t *frame)
{
    if (!lock) return false;
    xSemaphoreTake(lock, portMAX_DELAY);
    if (visit != cached_visit || !cue_count) {
        xSemaphoreGive(lock);
        return false;
    }
    unsigned low = 0, high = cue_count;
    while (low < high) {
        const unsigned middle = low + (high - low) / 2;
        if (cues[middle].time <= position) low = middle + 1;
        else high = middle;
    }
    if (low) {
        const unsigned index = low - 1;
        frame->cue_start = cues[index].time;
        frame->cue_end = low < cue_count ? cues[low].time : frame->cue_start + 4;
        copy_text(frame->lyric, sizeof(frame->lyric), text + cues[index].offset);
        frame->previous_lyric[0] = 0;
        for (unsigned p = index; p > 0; --p) {
            const char *line = text + cues[p-1].offset;
            if (*line) {
                copy_text(frame->previous_lyric, sizeof(frame->previous_lyric), line);
                break;
            }
        }
    } else {
        frame->lyric[0] = frame->previous_lyric[0] = 0;
        frame->cue_start = 0;
        frame->cue_end = cues[0].time;
    }
    frame->future_count = frame->future_index = 0;
    size_t used = 0;
    for (unsigned index = low; index < cue_count && frame->future_count < 32; ++index) {
        const char *line = text + cues[index].offset;
        const size_t length = strlen(line) + 1;
        if (length > sizeof(frame->future_text) - used) break;
        const unsigned next = frame->future_count++;
        frame->future_time[next] = cues[index].time;
        frame->future_offset[next] = used;
        memcpy(frame->future_text + used, line, length);
        used += length;
    }
    xSemaphoreGive(lock);
    return true;
}

unsigned song_cache_count(int visit)
{
    if (!lock) return 0;
    xSemaphoreTake(lock, portMAX_DELAY);
    const unsigned count = visit == cached_visit ? cue_count : 0;
    xSemaphoreGive(lock);
    return count;
}

uint32_t song_cache_character(int visit, unsigned index)
{
    if (!lock) return 0;
    xSemaphoreTake(lock, portMAX_DELAY);
    const uint32_t cp = cached_visit == visit && index < character_count ? characters[index] : 0;
    xSemaphoreGive(lock);
    return cp;
}
