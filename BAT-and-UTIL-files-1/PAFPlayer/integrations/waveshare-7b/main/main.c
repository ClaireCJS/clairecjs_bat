#include "board.h"
#include "network.h"
#include "player.h"

#include <arpa/inet.h>
#include <ctype.h>
#include <inttypes.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

#include "esp_log.h"
#include "esp_lv_adapter.h"
#include "esp_system.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/queue.h"
#include "lvgl.h"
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

static const char *TAG = "paf_display";
static const display_settings_t defaults = {
    .address = "192.168.0.17",
    .background = 0x101620,
    .text = 0xf3f5fa,
    .highlight = 0x5bffd1,
};
static display_settings_t settings;
static QueueHandle_t frames;
static QueueHandle_t artwork;
static player_frame_t current;
static album_art_t current_art;
static lv_image_dsc_t cover_source;

static lv_obj_t *lyrics_screen, *settings_screen;
static lv_obj_t *track_label, *album_label, *cover, *line_group;
static lv_span_t *sung, *unsung;
static lv_obj_t *ssid_input, *password_input, *address_input, *keyboard, *settings_note;
static lv_obj_t *background_input, *text_input, *highlight_input;
static char rendered_line[TEXT_CAPACITY];
static char accented_prefix[TEXT_CAPACITY];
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
    if (nvs_get_blob(store, "settings_v1", &saved, &size) == ESP_OK && size == sizeof(saved)
            && memchr(saved.ssid, 0, sizeof(saved.ssid))
            && memchr(saved.password, 0, sizeof(saved.password))
            && memchr(saved.address, 0, sizeof(saved.address))
            && valid_address(saved.address)) {
        settings = saved;
    }
    nvs_close(store);
}

static esp_err_t write_settings(const display_settings_t *next)
{
    nvs_handle_t store;
    esp_err_t result = nvs_open("paf_display", NVS_READWRITE, &store);
    if (result != ESP_OK) return result;
    result = nvs_set_blob(store, "settings_v1", next, sizeof(*next));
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
    set_hex_field(highlight_input, settings.highlight);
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
            || !parse_color(lv_textarea_get_text(text_input), &next.text)
            || !parse_color(lv_textarea_get_text(highlight_input), &next.highlight)) {
        lv_label_set_text(settings_note, "Enter six hex digits for each color, for example #5BFFD1.");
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
    highlight_input = make_field("Sung lyric color", 532, 265, 7, hex_keys);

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

static void create_lyrics_screen(void)
{
    lyrics_screen = lv_obj_create(NULL);
    lv_obj_remove_flag(lyrics_screen, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_style_bg_color(lyrics_screen, lv_color_hex(settings.background), 0);
    make_button(lyrics_screen, "Settings", 866, 22, 130, open_settings);
    track_label = make_label(lyrics_screen, "", &lv_font_montserrat_24, settings.text, 34, 30);
    lv_obj_set_width(track_label, 808);
    lv_label_set_long_mode(track_label, LV_LABEL_LONG_DOT);
    album_label = make_label(lyrics_screen, "", &lv_font_montserrat_20, settings.text, 34, 64);
    lv_obj_set_style_text_opa(album_label, LV_OPA_70, 0);
    lv_obj_set_width(album_label, 808);
    lv_label_set_long_mode(album_label, LV_LABEL_LONG_DOT);

    cover = lv_image_create(lyrics_screen);
    lv_obj_add_flag(cover, LV_OBJ_FLAG_HIDDEN);
    line_group = lv_spangroup_create(lyrics_screen);
    lv_spangroup_set_align(line_group, LV_TEXT_ALIGN_CENTER);
    lv_spangroup_set_overflow(line_group, LV_SPAN_OVERFLOW_ELLIPSIS);
    lv_spangroup_set_max_lines(line_group, 8);
    lv_obj_set_style_text_line_space(line_group, 9, 0);
    sung = lv_spangroup_add_span(line_group);
    unsung = lv_spangroup_add_span(line_group);
    lv_style_set_text_color(lv_span_get_style(sung), lv_color_hex(settings.highlight));
    lv_style_set_text_color(lv_span_get_style(unsung), lv_color_hex(settings.text));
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

static bool art_matches(const album_art_t *art)
{
    return current.state == TRACK_ACTIVE && current.art_count > 0
        && current.art_generation == art->generation && current.track_visit == art->track_visit;
}

static bool update_art(void)
{
    bool resized = false;
    if (current_art.pixels && !art_matches(&current_art)) {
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
        lv_obj_set_pos(cover, 34 + (ART_SIZE - incoming.width) / 2, 179 + (ART_SIZE - incoming.height) / 2);
        lv_obj_remove_flag(cover, LV_OBJ_FLAG_HIDDEN);
        resized = true;
    }
    return resized;
}

static const char *large_text(void)
{
    switch (current.state) {
    case NEED_WIFI: return "Open Settings to connect to Wi-Fi";
    case CONNECTING_WIFI: return "Connecting to Wi-Fi...";
    case WAITING_FOR_PLAYER: return "Waiting for PAFPlayer...";
    case PLAYER_IDLE: return "Waiting for music...";
    case TRACK_ACTIVE: return *current.lyric ? current.lyric : current.title;
    }
    return "";
}

static void refresh_display(lv_timer_t *timer)
{
    if (xQueueReceive(frames, &current, 0) == pdTRUE) {
        lv_label_set_text(track_label, *current.lyric ? current.title : "");
        lv_label_set_text(album_label, current.album);
    }
    const bool resized = update_art();
    const char *line = large_text();
    const bool lyric = current.state == TRACK_ACTIVE && *current.lyric;
    const size_t edge = lyric
        ? player_highlight_bytes(&current, (esp_timer_get_time() - current.received_us) / 1000000.0) : 0;
    const bool content_changed = strcmp(rendered_line, line) != 0 || rendered_as_lyric != lyric;
    if (!resized && !content_changed && rendered_edge == edge) return;

    if (content_changed || resized) {
        strcpy(rendered_line, line);
        rendered_as_lyric = lyric;
        const lv_font_t *font = strlen(line) > 180 ? &lv_font_montserrat_32
            : strlen(line) > 98 ? &lv_font_montserrat_40 : &lv_font_montserrat_48;
        lv_style_set_text_font(lv_span_get_style(sung), font);
        lv_style_set_text_font(lv_span_get_style(unsung), font);
        const int left = current_art.pixels ? 364 : 34;
        lv_obj_set_width(line_group, SCREEN_WIDTH - left - 34);
        lv_obj_set_x(line_group, left);
    }
    rendered_edge = edge;
    memcpy(accented_prefix, rendered_line, edge);
    accented_prefix[edge] = '\0';
    lv_span_set_text_static(sung, accented_prefix);
    lv_span_set_text_static(unsung, rendered_line + edge);
    lv_spangroup_refresh(line_group);
    if (content_changed || resized) {
        lv_obj_update_layout(line_group);
        int top = 327 - lv_obj_get_height(line_group) / 2;
        lv_obj_set_y(line_group, top > 110 ? top : 110);
    }
}

void app_main(void)
{
    ESP_ERROR_CHECK(nvs_flash_init());
    load_settings();
    frames = xQueueCreate(1, sizeof(player_frame_t));
    artwork = xQueueCreate(2, sizeof(album_art_t));
    if (!frames || !artwork) {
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
    lv_timer_create(refresh_display, 50, NULL);
    esp_lv_adapter_unlock();
    ESP_ERROR_CHECK(display_board_enable_backlight());

    if (*settings.ssid && player_network_start(settings.ssid, settings.password, settings.address,
                                               frames, artwork) != ESP_OK) {
        player_frame_t failed = {.state = NEED_WIFI};
        xQueueOverwrite(frames, &failed);
    }
}
