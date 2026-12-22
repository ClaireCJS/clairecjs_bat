
#include <assert.h>
#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "player.h"

enum { LV_OBJ_FLAG_HIDDEN = 1 };
typedef struct { bool hidden; char text[TEXT_CAPACITY]; } lv_obj_t;
static lv_obj_t preview = { .hidden = true };
static lv_obj_t *next_lyric_label = &preview;
static char rendered_preview[TEXT_CAPACITY];
static player_frame_t current;

static bool lv_obj_has_flag(lv_obj_t *object, int flag) {
    assert(flag == LV_OBJ_FLAG_HIDDEN);
    return object->hidden;
}
static void lv_label_set_text(lv_obj_t *object, const char *text) { strcpy(object->text, text); }
static void lv_obj_add_flag(lv_obj_t *object, int flag) { assert(flag == LV_OBJ_FLAG_HIDDEN); object->hidden = true; }
static void lv_obj_remove_flag(lv_obj_t *object, int flag) { assert(flag == LV_OBJ_FLAG_HIDDEN); object->hidden = false; }
static void normalize_display_text(char *out, size_t size, const char *text)
{
    // The onboard font has ASCII apostrophes but may omit curly quotes.
    const unsigned char *source = (const unsigned char *)text;
    size_t length = 0;
    while (*source && length < size - 1) {
        if (source[0] == 0xe2 && source[1] == 0x80 &&
                (source[2] == 0x98 || source[2] == 0x99)) {
            out[length++] = 0x27;
            source += 3;
        } else {
            out[length++] = *source++;
        }
    }
    if ((*source & 0xc0) == 0x80) {
        while (length && (((unsigned char)out[length - 1] & 0xc0) == 0x80)) --length;
        if (length) --length;
    }
    out[length] = 0;
}

static bool update_next_lyric(bool has_new_frame, bool cue_advanced)
{
    if (!has_new_frame && !cue_advanced) return false;

    char next[TEXT_CAPACITY];
    normalize_display_text(next, sizeof(next), player_next_lyric(&current));
    const bool visible = *next != 0;
    const bool was_visible = !lv_obj_has_flag(next_lyric_label, LV_OBJ_FLAG_HIDDEN);
    if (strcmp(rendered_preview, next)) {
        strcpy(rendered_preview, next);
        lv_label_set_text(next_lyric_label, rendered_preview);
    }
    if (visible == was_visible) return false;

    if (visible) {
        lv_obj_remove_flag(next_lyric_label, LV_OBJ_FLAG_HIDDEN);
    } else {
        lv_obj_add_flag(next_lyric_label, LV_OBJ_FLAG_HIDDEN);
    }
    return true;
}


static void emit_sample(double position) {
    printf("%.6f %d ", position, !preview.hidden);
    for (const unsigned char *p = (unsigned char *)preview.text; *p; ++p) printf("%02x", *p);
    putchar('\n');
}
int main(int argc, char **argv) {
    assert(argc == 2);
    FILE *status = fopen(argv[1], "rb");
    assert(status);
    assert(fseek(status, 0, SEEK_END) == 0);
    const long length = ftell(status);
    rewind(status);
    assert(length > 0 && length < 1024 * 1024);
    char *json = calloc((size_t)length + 1, 1);
    assert(json && fread(json, 1, (size_t)length, status) == (size_t)length);
    fclose(status);
    assert(player_parse_status(json, 0, 0, &current));
    assert(current.speed > 0 && current.future_count >= 4);
    update_next_lyric(true, false);
    emit_sample(current.position);
    char initial[TEXT_CAPACITY];
    strcpy(initial, preview.text);
    bool initial_hidden = preview.hidden;
    while (current.future_index < current.future_count) {
        const double target = current.future_time[current.future_index] + 0.00001;
        const unsigned previous = current.future_index;
        const double position = player_advance_lyrics(&current, (target - current.position) / current.speed);
        assert(current.future_index > previous);
        update_next_lyric(false, true);
        if (current.future_index < current.future_count) emit_sample(position);
    }
    assert(preview.hidden);
    assert(player_parse_status(json, 0, 0, &current));
    update_next_lyric(true, false);
    assert(preview.hidden == initial_hidden && strcmp(initial, preview.text) == 0);
    assert(player_parse_status("{\"playing\":false,\"paused\":false}", 0, 0, &current));
    update_next_lyric(true, false);
    assert(preview.hidden);
    free(json);
    return 0;
}
