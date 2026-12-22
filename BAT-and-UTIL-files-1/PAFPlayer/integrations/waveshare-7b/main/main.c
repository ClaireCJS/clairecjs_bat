#include "board.h"
#include "network.h"
#include "player.h"

#include <arpa/inet.h>
#include "lwip/sockets.h"
#include <ctype.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>

#include "esp_log.h"
#include "esp_heap_caps.h"
#include "freertos/idf_additions.h"
#include "esp_lv_adapter.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "lvgl.h"
#include "src/misc/lv_area_private.h"
#include "src/misc/lv_text_private.h"
#include "src/misc/cache/instance/lv_image_cache.h"
#include "src/misc/cache/instance/lv_image_header_cache.h"
#include "nvs.h"
#include "nvs_flash.h"

typedef struct {
    char ssid[33];
    char password[65];
    char address[16];
    uint32_t background;
    uint32_t text;
    uint32_t highlight;
} display_settings_t;

enum { HIGHLIGHT_RAINBOW = 0x1000000, LEGACY_DEFAULT_HIGHLIGHT = 0x5bffd1 };

static const char *TAG = "paf_display";
static const display_settings_t defaults = {
    .address = "192.168.0.17",
    .background = 0x101620,
    .text = 0xf3f5fa,
    .highlight = HIGHLIGHT_RAINBOW,
};
static display_settings_t settings;
static QueueHandle_t frames;
static QueueHandle_t artwork;
static player_frame_t current;
static album_art_t current_art;
static lv_image_dsc_t cover_source;

static lv_obj_t *lyrics_screen, *settings_screen;
static lv_obj_t *track_label, *album_label, *cover, *line_group, *next_lyric_label;
static lv_obj_t *playback_bar;
static lv_obj_t *clock_label;
static int playback_pixels;
static lv_obj_t *ssid_input, *password_input, *address_input, *keyboard, *settings_note;
static lv_obj_t *background_input, *text_input, *highlight_input;
static char rendered_line[TEXT_CAPACITY];
static char rendered_preview[TEXT_CAPACITY];
static struct {
    lv_point_t pos;
    uint32_t codepoint;
    unsigned advance, start;
} *glyphs;
static unsigned glyph_count;
static unsigned sweep_width;
static bool rendered_with_emoji;
static lv_image_dsc_t emoji_sprites[FRAME_EMOJI_COUNT];
static const char *const emoji_words[FRAME_EMOJI_COUNT] = {
    "cat", "dog", "fire", "love", "heart", "sun", "moon", "star", "music", "rain",
    "snow", "water", "flower", "rose", "bird", "kiss", "dance", "night", "light",
    "house", "car", "tree", "eyes", "hand", "world"
};
static const uint8_t *prepared_emoji_atlas;
static struct { lv_point_t pos; unsigned icon; } emoji_runs[TEXT_CAPACITY / 3];
static unsigned emoji_run_count;
static size_t rendered_edge;
static bool rendered_as_lyric;

static bool valid_address(const char *address)
{
    struct in_addr ip;
    return inet_pton(AF_INET, address, &ip) == 1;
}

static bool parse_color(const char *text, uint32_t *color)
{
    if (*text == '#') ++text;
    if (strlen(text) != 6) return false;
    for (size_t i = 0; i < 6; ++i) {
        if (!isxdigit((unsigned char)text[i])) return false;
    }
    *color = strtoul(text, NULL, 16);
    return true;
}

static bool valid_password(const char *password)
{
    const size_t length = strlen(password);
    if (!length || (length >= 8 && length <= 63)) return true;
    if (length != 64) return false;
    for (size_t i = 0; i < length; ++i) {
        if (!isxdigit((unsigned char)password[i])) return false;
    }
    return true;
}

static void load_settings(void)
{
    settings = defaults;
    nvs_handle_t store;
    if (nvs_open("paf_display", NVS_READONLY, &store) != ESP_OK) return;
    display_settings_t saved;
    size_t size = sizeof(saved);
    esp_err_t result = nvs_get_blob(store, "settings_v2", &saved, &size);
    const bool legacy = result == ESP_ERR_NVS_NOT_FOUND;
    if (legacy) {
        size = sizeof(saved);
        result = nvs_get_blob(store, "settings_v1", &saved, &size);
    }
    if (result == ESP_OK && size == sizeof(saved)
            && memchr(saved.ssid, 0, sizeof(saved.ssid))
            && memchr(saved.password, 0, sizeof(saved.password))
            && memchr(saved.address, 0, sizeof(saved.address))
            && valid_address(saved.address)) {
        settings = saved;
        if (legacy && settings.highlight == LEGACY_DEFAULT_HIGHLIGHT) {
            settings.highlight = HIGHLIGHT_RAINBOW;
        }
    }
    nvs_close(store);
}

static esp_err_t write_settings(const display_settings_t *next)
{
    nvs_handle_t store;
    esp_err_t result = nvs_open("paf_display", NVS_READWRITE, &store);
    if (result != ESP_OK) return result;
    result = nvs_set_blob(store, "settings_v2", next, sizeof(*next));
    if (result == ESP_OK) result = nvs_commit(store);
    nvs_close(store);
    return result;
}

static lv_obj_t *make_label(lv_obj_t *parent, const char *text, const lv_font_t *font,
                            uint32_t color, int x, int y)
{
    lv_obj_t *label = lv_label_create(parent);
    lv_label_set_text(label, text);
    lv_obj_set_style_text_font(label, font, 0);
    lv_obj_set_style_text_color(label, lv_color_hex(color), 0);
    lv_obj_set_pos(label, x, y);
    return label;
}

static lv_obj_t *make_button(lv_obj_t *parent, const char *text, int x, int y, int width,
                             lv_event_cb_t clicked)
{
    lv_obj_t *button = lv_button_create(parent);
    lv_obj_set_size(button, width, 52);
    lv_obj_set_pos(button, x, y);
    lv_obj_set_style_bg_color(button, lv_color_hex(0x233347), 0);
    lv_obj_set_style_radius(button, 9, 0);
    lv_obj_t *label = make_label(button, text, &lv_font_montserrat_20, 0xf3f5fa, 0, 0);
    lv_obj_center(label);
    lv_obj_add_event_cb(button, clicked, LV_EVENT_CLICKED, NULL);
    return button;
}

static void set_hex_field(lv_obj_t *field, uint32_t color)
{
    char hex[8];
    snprintf(hex, sizeof(hex), "#%06" PRIX32, color & UINT32_C(0xffffff));
    lv_textarea_set_text(field, hex);
}

static void open_settings(lv_event_t *event)
{
    lv_textarea_set_text(ssid_input, settings.ssid);
    lv_textarea_set_text(password_input, settings.password);
    lv_textarea_set_text(address_input, settings.address);
    set_hex_field(background_input, settings.background);
    set_hex_field(text_input, settings.text);
    if (settings.highlight == HIGHLIGHT_RAINBOW) {
        lv_textarea_set_text(highlight_input, "Rainbow");
    } else {
        set_hex_field(highlight_input, settings.highlight);
    }
    lv_label_set_text(settings_note, "");
    lv_keyboard_set_textarea(keyboard, NULL);
    lv_obj_add_flag(keyboard, LV_OBJ_FLAG_HIDDEN);
    lv_screen_load(settings_screen);
}

static void close_settings(lv_event_t *event)
{
    lv_keyboard_set_textarea(keyboard, NULL);
    lv_screen_load(lyrics_screen);
}

static void restart_after_save(lv_timer_t *timer)
{
    esp_restart();
}

static void save_settings(lv_event_t *event)
{
    const char *ssid = lv_textarea_get_text(ssid_input);
    const char *password = lv_textarea_get_text(password_input);
    const char *address = lv_textarea_get_text(address_input);
    display_settings_t next = {0};
    if (!*ssid || strlen(ssid) >= sizeof(next.ssid)) {
        lv_label_set_text(settings_note, "Enter a Wi-Fi network name of 1-32 bytes.");
        return;
    }
    if (!valid_password(password)) {
        lv_label_set_text(settings_note, "Use an 8-63 character Wi-Fi password, or leave it empty for open Wi-Fi.");
        return;
    }
    if (!valid_address(address)) {
        lv_label_set_text(settings_note, "Enter the PC's IPv4 address, for example 192.168.0.17.");
        return;
    }
    if (!parse_color(lv_textarea_get_text(background_input), &next.background)
            || !parse_color(lv_textarea_get_text(text_input), &next.text)) {
        lv_label_set_text(settings_note, "Enter six hex digits for background and text colors.");
        return;
    }
    const char *highlight = lv_textarea_get_text(highlight_input);
    if (strcasecmp(highlight, "rainbow") == 0) {
        next.highlight = HIGHLIGHT_RAINBOW;
    } else if (!parse_color(highlight, &next.highlight)) {
        lv_label_set_text(settings_note, "Enter Rainbow or a hex color such as #5BFFD1.");
        return;
    }
    strcpy(next.ssid, ssid);
    strcpy(next.password, password);
    strcpy(next.address, address);
    if (write_settings(&next) != ESP_OK) {
        lv_label_set_text(settings_note, "Settings could not be saved. Try again.");
        return;
    }
    lv_obj_add_state(lv_event_get_target_obj(event), LV_STATE_DISABLED);
    lv_label_set_text(settings_note, "Saved. Restarting...");
    lv_timer_create(restart_after_save, 350, NULL);
}

static void keyboard_finished(lv_event_t *event)
{
    lv_keyboard_set_textarea(keyboard, NULL);
    lv_obj_add_flag(keyboard, LV_OBJ_FLAG_HIDDEN);
}

static void open_keyboard(lv_event_t *event)
{
    lv_obj_t *field = lv_event_get_target_obj(event);
    lv_keyboard_set_mode(keyboard, field == address_input ? LV_KEYBOARD_MODE_NUMBER : LV_KEYBOARD_MODE_TEXT_LOWER);
    lv_keyboard_set_textarea(keyboard, field);
    lv_obj_remove_flag(keyboard, LV_OBJ_FLAG_HIDDEN);
}

static lv_obj_t *make_field(const char *label, int x, int y, uint32_t length, const char *accepted)
{
    make_label(settings_screen, label, &lv_font_montserrat_20, 0xc7d4e5, x, y);
    lv_obj_t *field = lv_textarea_create(settings_screen);
    lv_obj_set_pos(field, x, y + 28);
    lv_obj_set_size(field, 454, 48);
    lv_obj_set_style_text_font(field, &lv_font_montserrat_20, 0);
    lv_textarea_set_one_line(field, true);
    lv_textarea_set_max_length(field, length);
    if (accepted) lv_textarea_set_accepted_chars(field, accepted);
    lv_obj_add_event_cb(field, open_keyboard, LV_EVENT_CLICKED, NULL);
    return field;
}

static void create_settings_screen(void)
{
    settings_screen = lv_obj_create(NULL);
    lv_obj_remove_flag(settings_screen, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_style_bg_color(settings_screen, lv_color_hex(0x101620), 0);
    make_label(settings_screen, "Display settings", &lv_font_montserrat_32, 0xf3f5fa, 36, 32);
    make_button(settings_screen, "Back", 748, 24, 104, close_settings);
    make_button(settings_screen, "Save", 870, 24, 116, save_settings);

    ssid_input = make_field("Wi-Fi network name (2.4 GHz)", 36, 93, 32, NULL);
    password_input = make_field("Wi-Fi password", 36, 179, 64, NULL);
    lv_textarea_set_password_mode(password_input, true);
    address_input = make_field("PAFPlayer PC address", 36, 265, 15, "0123456789.");
    static const char hex_keys[] = "#0123456789abcdefABCDEF";
    background_input = make_field("Background color", 532, 93, 7, hex_keys);
    text_input = make_field("Text color", 532, 179, 7, hex_keys);
    highlight_input = make_field("Sung lyric color or Rainbow", 532, 265, 7,
                                  "#0123456789abcdefABCDEFrRiInNoOwW");

    settings_note = make_label(settings_screen, "", &lv_font_montserrat_20, 0x8ef3cd, 36, 352);
    lv_obj_set_width(settings_note, 950);
    keyboard = lv_keyboard_create(settings_screen);
    lv_obj_set_size(keyboard, SCREEN_WIDTH, 210);
    lv_obj_set_style_text_font(keyboard, &lv_font_montserrat_20, LV_PART_ITEMS);
    lv_obj_align(keyboard, LV_ALIGN_BOTTOM_MID, 0, 0);
    lv_obj_add_event_cb(keyboard, keyboard_finished, LV_EVENT_READY, NULL);
    lv_obj_add_event_cb(keyboard, keyboard_finished, LV_EVENT_CANCEL, NULL);
    lv_obj_add_flag(keyboard, LV_OBJ_FLAG_HIDDEN);
}

static lv_obj_t *touch_surface, *controls[6];
static lv_timer_t *hide_timer;
static const char *actions[] = {"seek-back-10", "pause-toggle", "seek-forward-10", "volume-down-5", "volume-up-5"};

static void hide_controls(lv_timer_t *timer)
{
    for (unsigned i = 0; i < 6; i++) lv_obj_add_flag(controls[i], LV_OBJ_FLAG_HIDDEN);
    lv_obj_remove_flag(clock_label, LV_OBJ_FLAG_HIDDEN);
    lv_timer_pause(timer);
}

static void reveal_controls(lv_event_t *event)
{
    for (unsigned i = 0; i < 6; i++) lv_obj_remove_flag(controls[i], LV_OBJ_FLAG_HIDDEN);
    lv_obj_add_flag(clock_label, LV_OBJ_FLAG_HIDDEN);
    lv_timer_reset(hide_timer);
    lv_timer_resume(hide_timer);
}

static void tap_control(lv_event_t *event)
{
    for (unsigned i = 0; i < 5; i++) {
        if (controls[i] == lv_event_get_target(event)) player_send_action(actions[i]);
    }
    reveal_controls(event);
}

static const lv_point_t text_outline_offsets[] = {
    {-3, 0}, {3, 0}, {0, -3}, {0, 3}, {-2, -2}, {2, -2}, {-2, 2}, {2, 2},
};

static void draw_lyrics(lv_event_t *event)
{
    lv_area_t box;
    lv_obj_get_coords(line_group, &box);
    lv_draw_label_dsc_t dsc;
    lv_draw_label_dsc_init(&dsc);
    dsc.font = &lv_font_montserrat_48;
    lv_layer_t *layer = lv_event_get_layer(event);
    const lv_area_t original_clip = layer->_clip_area;
    const bool rainbow = rendered_as_lyric && settings.highlight == HIGHLIGHT_RAINBOW;
    const lv_color_t text_color = lv_color_hex(settings.text);
    const lv_color_t highlight_color = lv_color_hex(settings.highlight & 0xffffff);
    for (unsigned i = 0; i < glyph_count; i++) {
        if (glyphs[i].codepoint <= ' ') continue;
        lv_point_t pos = {box.x1 + glyphs[i].pos.x, box.y1 + glyphs[i].pos.y};
        const unsigned fill = rendered_edge > glyphs[i].start ? rendered_edge - glyphs[i].start : 0;
        dsc.color = lv_color_black();
        dsc.opa = LV_OPA_COVER;
        for (unsigned n = 0; n < sizeof(text_outline_offsets) / sizeof(text_outline_offsets[0]); ++n) {
            lv_point_t edge = {pos.x + text_outline_offsets[n].x, pos.y + text_outline_offsets[n].y};
            lv_draw_character(layer, &dsc, &edge, glyphs[i].codepoint);
        }
        dsc.opa = LV_OPA_COVER;
        const uint16_t hue = i * 300 / glyph_count;
        const lv_color_t sung_color = rainbow ? lv_color_hsv_to_rgb(hue, 75, 100) : highlight_color;
        const lv_color_t unsung_color = rainbow ? lv_color_hsv_to_rgb(hue, 75, 59) : text_color;
        dsc.color = rendered_as_lyric && fill >= glyphs[i].advance ? sung_color : unsung_color;
        lv_draw_character(layer, &dsc, &pos, glyphs[i].codepoint);
        if (rendered_as_lyric && fill && fill < glyphs[i].advance) {
            int boundary = pos.x + (int)fill - 1;
            if (boundary >= original_clip.x1) {
                if (boundary < original_clip.x2) layer->_clip_area.x2 = boundary;
                dsc.color = sung_color;
                lv_draw_character(layer, &dsc, &pos, glyphs[i].codepoint);
                layer->_clip_area = original_clip;
            }
        }
    }
    for (unsigned i = 0; i < emoji_run_count; i++) {
        const int x = box.x1 + emoji_runs[i].pos.x;
        const int y = box.y1 + emoji_runs[i].pos.y;
        lv_area_t area = {x, y, x + FRAME_EMOJI_SIZE - 1, y + FRAME_EMOJI_SIZE - 1};
        lv_draw_image_dsc_t image;
        lv_draw_image_dsc_init(&image);
        image.src = &emoji_sprites[emoji_runs[i].icon];
        lv_draw_image(layer, &image, &area);
    }
}

static void layout_emoji(const uint8_t *atlas, const lv_font_t *font)
{
    emoji_run_count = 0;
    if (!atlas) return;
    if (atlas != prepared_emoji_atlas) {
        enum { STRIDE = FRAME_EMOJI_SIZE * 4, BYTES = STRIDE * FRAME_EMOJI_SIZE };
        for (unsigned i = 0; i < FRAME_EMOJI_COUNT; i++) {
            emoji_sprites[i] = (lv_image_dsc_t){
                .header = {.magic = LV_IMAGE_HEADER_MAGIC, .cf = LV_COLOR_FORMAT_ARGB8888,
                    .w = FRAME_EMOJI_SIZE, .h = FRAME_EMOJI_SIZE, .stride = STRIDE},
                .data = atlas + i * BYTES, .data_size = BYTES,
            };
        }
        prepared_emoji_atlas = atlas;
    }
    for (unsigned first = 0, end = 0; first < glyph_count; first = end) {
        char word[16];
        for (end = first; end < glyph_count; end++) {
            const uint32_t c = glyphs[end].codepoint;
            if (c > 127 || !(isalnum((int)c) || c == '\'')) break;
            if (end - first < sizeof(word) - 1) word[end - first] = (char)tolower((int)c);
        }
        if (end == first) { end++; continue; }
        const unsigned length = end - first;
        if (length >= sizeof(word) || glyphs[first].pos.y != glyphs[end - 1].pos.y) continue;
        word[length] = 0;
        for (unsigned icon = 0; icon < FRAME_EMOJI_COUNT; icon++) {
            if (strcmp(word, emoji_words[icon]) != 0) continue;
            const int right = glyphs[end - 1].pos.x + glyphs[end - 1].advance;
            emoji_runs[emoji_run_count].pos = (lv_point_t){
                (glyphs[first].pos.x + right - FRAME_EMOJI_SIZE) / 2,
                glyphs[first].pos.y + font->line_height,
            };
            emoji_runs[emoji_run_count++].icon = icon;
            break;
        }
    }
}

enum {
    HEADER_LEFT = 34,
    HEADER_RIGHT = SCREEN_WIDTH - 18,
    TITLE_TOP = 2,
    TITLE_HEIGHT = 98,
    METADATA_TOP = 102,
    SETTINGS_LEFT = SCREEN_WIDTH - 82,
    CLOCK_LEFT = SCREEN_WIDTH - 170,
    CLOCK_RIGHT = SCREEN_WIDTH - 18,
    LYRIC_TOP = 134,
    LYRIC_BOTTOM = 582,
    PREVIEW_TOP = 464,
    PREVIEW_BOTTOM = 526,
    PREVIEW_GAP = 12,
};

static void draw_label_glow(lv_event_t *event)
{
    lv_obj_t *label = lv_event_get_current_target(event);
    const char *text = lv_label_get_text(label);
    if (!*text) return;

    lv_layer_t *layer = lv_event_get_layer(event);
    lv_area_t bounds, clip;
    lv_obj_get_content_coords(label, &bounds);
    if (!lv_area_intersect(&clip, &bounds, &layer->_clip_area)) return;

    lv_draw_label_dsc_t glow;
    lv_draw_label_dsc_init(&glow);
    glow.base.layer = layer;
    lv_obj_init_draw_label_dsc(label, LV_PART_MAIN, &glow);
    glow.text = text;
    glow.flag = (label == next_lyric_label || label == track_label) ? LV_TEXT_FLAG_NONE : LV_TEXT_FLAG_EXPAND;
    glow.color = lv_color_black();
    glow.opa = LV_OPA_COVER;
    lv_bidi_calculate_align(&glow.align, &glow.bidi_dir, text);

    const lv_area_t original_clip = layer->_clip_area;
    layer->_clip_area = clip;
    for (unsigned i = 0; i < sizeof(text_outline_offsets) / sizeof(text_outline_offsets[0]); ++i) {
        glow.ofs_x = text_outline_offsets[i].x;
        glow.ofs_y = text_outline_offsets[i].y;
        lv_draw_label(layer, &glow, &bounds);
    }
    layer->_clip_area = original_clip;
}

static void create_lyrics_screen(void)
{
    lyrics_screen = lv_obj_create(NULL);
    lv_obj_remove_flag(lyrics_screen, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_style_bg_color(lyrics_screen, lv_color_hex(settings.background), 0);
    cover = lv_image_create(lyrics_screen);
    lv_obj_add_flag(cover, LV_OBJ_FLAG_HIDDEN);
    lv_obj_t *header = lv_obj_create(lyrics_screen);
    lv_obj_remove_style_all(header);
    lv_obj_remove_flag(header, LV_OBJ_FLAG_SCROLLABLE | LV_OBJ_FLAG_CLICKABLE);
    lv_obj_set_size(header, SCREEN_WIDTH, LYRIC_TOP);
    lv_obj_set_pos(header, 0, 0);
    track_label = make_label(header, "", &lv_font_montserrat_40, 0xe77bff, HEADER_LEFT, TITLE_TOP);
    lv_obj_set_size(track_label, HEADER_RIGHT - HEADER_LEFT, TITLE_HEIGHT);
    lv_obj_set_style_text_line_space(track_label, 0, 0);
    lv_label_set_long_mode(track_label, LV_LABEL_LONG_WRAP);
    lv_obj_add_event_cb(track_label, draw_label_glow, LV_EVENT_DRAW_MAIN_BEGIN, NULL);
    album_label = make_label(header, "", &lv_font_montserrat_20, 0xd969ed, HEADER_LEFT, METADATA_TOP);
    lv_obj_set_size(album_label, CLOCK_LEFT - HEADER_LEFT - 12, lv_font_montserrat_20.line_height);
    lv_label_set_long_mode(album_label, LV_LABEL_LONG_CLIP);
    lv_obj_add_event_cb(album_label, draw_label_glow, LV_EVENT_DRAW_MAIN_BEGIN, NULL);
    clock_label = make_label(header, "", &lv_font_montserrat_24, 0xe77bff, CLOCK_LEFT, METADATA_TOP);
    lv_obj_set_size(clock_label, CLOCK_RIGHT - CLOCK_LEFT, lv_font_montserrat_24.line_height);
    lv_obj_set_style_text_align(clock_label, LV_TEXT_ALIGN_RIGHT, 0);
    lv_label_set_long_mode(clock_label, LV_LABEL_LONG_CLIP);
    lv_obj_add_event_cb(clock_label, draw_label_glow, LV_EVENT_DRAW_MAIN_BEGIN, NULL);

    lv_obj_t *lyric_viewport = lv_obj_create(lyrics_screen);
    lv_obj_remove_style_all(lyric_viewport);
    lv_obj_remove_flag(lyric_viewport, LV_OBJ_FLAG_SCROLLABLE | LV_OBJ_FLAG_CLICKABLE | LV_OBJ_FLAG_OVERFLOW_VISIBLE);
    lv_obj_set_size(lyric_viewport, SCREEN_WIDTH, LYRIC_BOTTOM - LYRIC_TOP);
    lv_obj_set_pos(lyric_viewport, 0, LYRIC_TOP);
    line_group = lv_label_create(lyric_viewport);
    lv_obj_set_style_transform_pivot_x(line_group, 0, 0);
    lv_obj_set_style_transform_pivot_y(line_group, 0, 0);
    lv_obj_set_style_text_font(line_group, &lv_font_montserrat_48, 0);
    lv_obj_set_style_text_align(line_group, LV_TEXT_ALIGN_CENTER, 0);
    lv_obj_set_style_text_opa(line_group, LV_OPA_TRANSP, 0);
    lv_obj_add_event_cb(line_group, draw_lyrics, LV_EVENT_DRAW_MAIN_END, NULL);
    lv_obj_set_style_text_line_space(line_group, 9, 0);

    next_lyric_label = make_label(lyrics_screen, "", &lv_font_montserrat_24, settings.text,
                                 40, PREVIEW_TOP);
    lv_obj_set_size(next_lyric_label, SCREEN_WIDTH - 80, PREVIEW_BOTTOM - PREVIEW_TOP);
    lv_label_set_long_mode(next_lyric_label, LV_LABEL_LONG_DOT);
    lv_obj_set_style_text_align(next_lyric_label, LV_TEXT_ALIGN_CENTER, 0);
    lv_obj_set_style_pad_ver(next_lyric_label, 2, 0);
    lv_obj_set_style_pad_hor(next_lyric_label, 12, 0);
    lv_obj_add_event_cb(next_lyric_label, draw_label_glow, LV_EVENT_DRAW_MAIN_BEGIN, NULL);
    lv_obj_add_flag(next_lyric_label, LV_OBJ_FLAG_HIDDEN);

    touch_surface = lv_obj_create(lyrics_screen);
    lv_obj_remove_style_all(touch_surface);
    lv_obj_set_size(touch_surface, SCREEN_WIDTH, 600);
    lv_obj_remove_flag(touch_surface, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_add_event_cb(touch_surface, reveal_controls, LV_EVENT_CLICKED, NULL);
    const char *labels[] = {LV_SYMBOL_LEFT " 10s", LV_SYMBOL_PLAY " / " LV_SYMBOL_PAUSE,
        "10s " LV_SYMBOL_RIGHT, LV_SYMBOL_VOLUME_MID " -", LV_SYMBOL_VOLUME_MAX " +"};
    for (unsigned i = 0; i < 5; i++)
        controls[i] = make_button(lyrics_screen, labels[i], 174 + i * 138, 536, 126, tap_control);
    controls[5] = make_button(lyrics_screen, LV_SYMBOL_SETTINGS, SETTINGS_LEFT, METADATA_TOP, 64, open_settings);
    lv_obj_set_height(controls[5], 32);  // Replaces the hidden clock while controls are visible.
    hide_timer = lv_timer_create(hide_controls, 5000, NULL);
    hide_controls(hide_timer);

    playback_bar = lv_obj_create(lyrics_screen);
    lv_obj_remove_style_all(playback_bar);
    lv_obj_remove_flag(playback_bar, LV_OBJ_FLAG_SCROLLABLE | LV_OBJ_FLAG_CLICKABLE);
    lv_obj_set_pos(playback_bar, 0, SCREEN_HEIGHT - 1);
    lv_obj_set_size(playback_bar, 1, 1);
    lv_obj_set_style_bg_color(playback_bar, lv_color_hex(0xff00ff), 0);
    lv_obj_set_style_bg_opa(playback_bar, LV_OPA_COVER, 0);
    lv_obj_add_flag(playback_bar, LV_OBJ_FLAG_HIDDEN);
}

static void unload_art(void)
{
    if (!current_art.pixels) return;
    lv_image_set_src(cover, NULL);
    lv_obj_add_flag(cover, LV_OBJ_FLAG_HIDDEN);
    lv_image_cache_drop(&cover_source);
    lv_image_header_cache_drop(&cover_source);
    free(current_art.pixels);
    current_art = (album_art_t){0};
}

static bool art_belongs_to_track(const album_art_t *art)
{
    return current.state == TRACK_ACTIVE && (current.art_count > 0 || current.movie || art->prefetched)
        && current.track_visit == art->track_visit;
}

static bool art_matches(const album_art_t *art)
{
    return art_belongs_to_track(art) && (art->prefetched || current.art_generation == art->generation);
}

static bool update_art(void)
{
    bool resized = false;
    // Keep showing this track's previous image until a replacement is ready.
    if (current_art.pixels && !art_belongs_to_track(&current_art)) {
        unload_art();
        resized = true;
    }
    album_art_t incoming;
    while (xQueueReceive(artwork, &incoming, 0) == pdTRUE) {
        if (!incoming.pixels || !art_matches(&incoming)) {
            free(incoming.pixels);
            continue;
        }
        unload_art();
        current_art = incoming;
        cover_source = (lv_image_dsc_t) {
            .header = {
                .magic = LV_IMAGE_HEADER_MAGIC,
                .cf = LV_COLOR_FORMAT_RGB565,
                .w = incoming.width,
                .h = incoming.height,
                .stride = incoming.stride,
            },
            .data = incoming.pixels,
            .data_size = (uint32_t)incoming.stride * incoming.height,
        };
        lv_image_set_src(cover, &cover_source);
        ESP_LOGI(TAG, "Displaying cover %dx%d visit=%d", incoming.width, incoming.height, incoming.track_visit);
        lv_image_set_pivot(cover, 0, 0);
        lv_obj_set_pos(cover, (SCREEN_WIDTH - incoming.width) / 2,
                       (SCREEN_HEIGHT - incoming.height) / 2);
        lv_obj_remove_flag(cover, LV_OBJ_FLAG_HIDDEN);
        resized = true;
    }
    return resized;
}

static const char *large_text(double position)
{
    switch (current.state) {
    case NEED_WIFI: return "Open Settings to connect to Wi-Fi";
    case CONNECTING_WIFI: return "Connecting to Wi-Fi...";
    case WAITING_FOR_PLAYER: return "Waiting for PAFPlayer...";
    case PLAYER_IDLE: return "Waiting for music...";
    case TRACK_ACTIVE: return player_caption(&current, position);
    }
    return "";
}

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

static void update_metadata_label(lv_obj_t *label, const char *text)
{
    char single_line[TEXT_CAPACITY];
    normalize_display_text(single_line, sizeof(single_line), text);
    for (char *cursor = single_line; *cursor; ++cursor) {
        if (*cursor == '\r' || *cursor == '\n' || *cursor == '\t') *cursor = ' ';
    }
    if (strcmp(lv_label_get_text(label), single_line)) {
        if (label == track_label) {
            const lv_font_t *fonts[] = {&lv_font_montserrat_40, &lv_font_montserrat_32, &lv_font_montserrat_24};
            const int width = HEADER_RIGHT - HEADER_LEFT;
            const lv_font_t *font = fonts[0];
            for (unsigned i = 0; i < sizeof(fonts) / sizeof(fonts[0]); ++i) {
                lv_point_t measured;
                font = fonts[i];
                lv_text_get_size(&measured, single_line, font, 0, 0, width, LV_TEXT_FLAG_NONE);
                if (measured.y <= TITLE_HEIGHT) break;
            }
            lv_obj_set_style_text_font(label, font, 0);
        }
        lv_label_set_text(label, single_line);
    }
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

static void update_local_clock(bool new_frame)
{
    static unsigned sample;
    static int64_t received_us;
    static int displayed_minute = -1;
    if (new_frame && current.local_clock_plus_one) {
        sample = current.local_clock_plus_one;
        received_us = current.received_us;
    }
    if (!sample) return;
    const int64_t elapsed = (esp_timer_get_time() - received_us) / 1000000;
    const int minute = (int)((sample - 1 + elapsed) % 86400) / 60;
    if (minute == displayed_minute) return;
    displayed_minute = minute;
    const int hour = minute / 60;
    lv_label_set_text_fmt(clock_label, "%d:%02d %s", hour % 12 ? hour % 12 : 12,
                          minute % 60, hour >= 12 ? "PM" : "AM");
}

static void refresh_display(lv_timer_t *timer)
{
    const bool has_new_frame = xQueueReceive(frames, &current, 0) == pdTRUE;
    update_local_clock(has_new_frame);
    if (has_new_frame) {
        update_metadata_label(track_label, current.title);
        update_metadata_label(album_label, current.album);
    }
    const double elapsed = (esp_timer_get_time() - current.received_us) / 1000000.0;
    const int progress_pixels = (int)(SCREEN_WIDTH * player_media_fraction(&current, elapsed));
    if (progress_pixels != playback_pixels) {
        playback_pixels = progress_pixels;
        if (progress_pixels) {
            lv_obj_set_width(playback_bar, progress_pixels);
            lv_obj_remove_flag(playback_bar, LV_OBJ_FLAG_HIDDEN);
        } else {
            lv_obj_add_flag(playback_bar, LV_OBJ_FLAG_HIDDEN);
        }
    }
    const unsigned previous_cue_index = current.future_index;
    const double position = player_advance_lyrics(&current, elapsed);
    const bool preview_resized = update_next_lyric(has_new_frame, current.future_index != previous_cue_index);
    const bool artwork_resized = update_art();
    const bool resized = preview_resized || artwork_resized;
    char line[TEXT_CAPACITY];
    normalize_display_text(line, sizeof(line), large_text(position));
    const bool lyric = current.state == TRACK_ACTIVE && *current.lyric;
    double progress = !lyric ? 0 : current.cue_end > current.cue_start ?
        (position - current.cue_start) / (current.cue_end - current.cue_start) : 1;
    if (progress < 0) progress = 0;
    if (progress > 1) progress = 1;
    const uint8_t *atlas = lyric && current.reverse_emoji ? player_emoji_atlas() : NULL;
    const bool content_changed = strcmp(rendered_line, line) != 0 || rendered_as_lyric != lyric
        || rendered_with_emoji != (atlas != NULL);
    if (!resized && !content_changed && rendered_edge == (size_t)(progress * sweep_width)) return;

    if (content_changed || resized) {
        if (content_changed && lyric) ESP_LOGI(TAG, "Lyric visit=%d cue=%.3fs rendered=%.3fs delta_ms=%.0f uptime_us=%lld",
            current.track_visit, current.cue_start, position, (position-current.cue_start)*1000, (long long)esp_timer_get_time());
        strcpy(rendered_line, line);
        rendered_as_lyric = lyric;
        rendered_with_emoji = atlas != NULL;
        const int left = 24;
        const int bottom = lv_obj_has_flag(next_lyric_label, LV_OBJ_FLAG_HIDDEN)
            ? LYRIC_BOTTOM : PREVIEW_TOP - PREVIEW_GAP;
        const int available = SCREEN_WIDTH - left - 24;
        const lv_font_t *font = &lv_font_montserrat_48;
        lv_point_t measured;
        int scale = lyric ? 640 : 256;
        int width;
        const int spacing = atlas ? FRAME_EMOJI_SIZE + 4 : 9;
        lv_obj_set_style_text_line_space(line_group, spacing, 0);
        for (;;) {
            width = available * 256 / scale;
            lv_text_get_size(&measured, line, font, 0, spacing, width, LV_TEXT_FLAG_NONE);
            if (atlas) measured.y += FRAME_EMOJI_SIZE;
            if ((measured.y * scale / 256 <= bottom - LYRIC_TOP && measured.x <= width) || scale <= 128) break;
            scale -= 16;
        }
        const int height = LV_MIN(measured.y, (bottom - LYRIC_TOP) * 256 / scale);
        lv_label_set_text_static(line_group, rendered_line);
        lv_obj_set_width(line_group, width);
        lv_obj_set_height(line_group, height);
        lv_obj_set_style_transform_scale_x(line_group, scale, 0);
        lv_obj_set_style_transform_scale_y(line_group, scale, 0);
        lv_obj_set_x(line_group, left);
        lv_obj_update_layout(line_group);
        lv_obj_set_y(line_group, (bottom - LYRIC_TOP - height * scale / 256) / 2);
        glyph_count = 0;
        for (uint32_t byte = 0; rendered_line[byte] && glyph_count < TEXT_CAPACITY; glyph_count++) {
            glyphs[glyph_count].codepoint = lv_text_encoded_next(rendered_line, &byte);
            lv_label_get_letter_pos(line_group, glyph_count, &glyphs[glyph_count].pos);
        }
        sweep_width = 0;
        for (unsigned i = 0; i < glyph_count; i++) {
            int advance = i + 1 < glyph_count && glyphs[i+1].pos.y == glyphs[i].pos.y ?
                glyphs[i+1].pos.x - glyphs[i].pos.x : lv_font_get_glyph_width(font, glyphs[i].codepoint, 0);
            glyphs[i].advance = advance > 0 ? advance : 0;
            glyphs[i].start = sweep_width;
            sweep_width += glyphs[i].advance;
        }
        layout_emoji(atlas, font);
    }
    rendered_edge = (size_t)(progress * sweep_width);
    lv_obj_invalidate(line_group);
}

void app_main(void)
{
    ESP_ERROR_CHECK(nvs_flash_init());
    load_settings();
    glyphs = heap_caps_calloc(TEXT_CAPACITY, sizeof(*glyphs), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    frames = xQueueCreateWithCaps(1, sizeof(player_frame_t), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    artwork = xQueueCreate(2, sizeof(album_art_t));
    if (!glyphs || !frames || !artwork) {
        ESP_LOGE(TAG, "Could not allocate display queues");
        return;
    }

    ESP_ERROR_CHECK(display_board_start());
    current.state = *settings.ssid ? CONNECTING_WIFI : NEED_WIFI;
    ESP_ERROR_CHECK(esp_lv_adapter_lock(-1));
    create_lyrics_screen();
    create_settings_screen();
    lv_screen_load(lyrics_screen);
    if (current.state == NEED_WIFI) open_settings(NULL);
    refresh_display(NULL);
    lv_timer_create(refresh_display, 36, NULL);
    esp_lv_adapter_unlock();
    ESP_ERROR_CHECK(display_board_enable_backlight());

    if (*settings.ssid && player_network_start(settings.ssid, settings.password, settings.address,
                                               frames, artwork) != ESP_OK) {
        ESP_LOGE(TAG, "Could not start display network worker");
        ESP_ERROR_CHECK(esp_lv_adapter_lock(-1));
        current.state = NEED_WIFI;
        esp_lv_adapter_unlock();
    }
    display_capture_start();
    display_board_start_recovery();
}
