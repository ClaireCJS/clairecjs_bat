#include "board.h"
#include "network.h"
#include "player.h"
#include "swarm.h"
#include "song_cache.h"
#include "lyric_layout.h"
#include "text_shadow.h"
#include "text_halo.h"
#include "alpha_scale.h"

#include <arpa/inet.h>
#include "lwip/sockets.h"
#include <ctype.h>
#include <inttypes.h>
#include <math.h>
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

enum { CLOCK_BOTTOM_LEFT, CLOCK_BOTTOM_RIGHT, CLOCK_TOP_LEFT, CLOCK_TOP_RIGHT, CLOCK_HIDDEN };
enum { CLOCK_DIGITAL, CLOCK_ANALOG };
enum { CLOCK_FACE_SIZE = 92, CLOCK_DIGITAL_WIDTH = 144, CLOCK_HORIZONTAL_MARGIN = 18 };

enum { HIGHLIGHT_RAINBOW = 0x1000000, LEGACY_DEFAULT_HIGHLIGHT = 0x5bffd1 };

static const char *TAG = "paf_display";
static const display_settings_t defaults = {
    .address = "192.168.0.17",
    .background = 0x101620,
    .text = 0xf3f5fa,
    .highlight = HIGHLIGHT_RAINBOW,
};
static display_settings_t settings;
static uint32_t header_colors[HEADER_COLOR_COUNT] = {0xd371ff, 0xff63cc, 0xffafc8, 0x85e8ff};
static swarm_header_theme_t last_shared_header;
static lv_obj_t *header_settings_screen, *header_keyboard, *header_note, *header_confirmation;
static lv_obj_t *header_inputs[HEADER_COLOR_COUNT];
static char plain_title[TEXT_CAPACITY];
static QueueHandle_t frames;
static QueueHandle_t artwork;
static player_frame_t current;
static album_art_t current_art;
static lv_image_dsc_t cover_source;

static lv_obj_t *lyrics_screen, *settings_screen;
static lv_obj_t *track_label, *album_label, *cover, *line_group, *next_lyric_label;
static lv_obj_t *previous_lyric_label;
static lv_obj_t *playback_bar;
static lv_obj_t *clock_label, *clock_face;
static lv_obj_t *clock_corner_picker, *clock_style_picker;
static uint8_t clock_corner = CLOCK_BOTTOM_LEFT, clock_style = CLOCK_DIGITAL;
static unsigned analog_seconds;
static void apply_clock_layout(void);
static void create_settings_screen(void);
static lv_obj_t *retry_image, *retry_badge;
static int playback_pixels;
static int art_repaint_row = -1;
static lv_obj_t *ssid_input, *password_input, *address_input, *keyboard, *settings_note;
static lv_obj_t *background_input, *text_input, *highlight_input;
static lv_obj_t *orientation_switch;
static bool upside_down;
static char rendered_line[TEXT_CAPACITY];
static char rendered_preview[TEXT_CAPACITY];
static char rendered_previous[TEXT_CAPACITY];
static lyric_glyph_t *glyphs;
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
static bool lyric_bitmap_ready;
static bool prepared_native_size;
static int rendered_scale = 256;
static int pending_display_visit;
static bool song_characters_ready;
static bool pending_full_speed;
static bool normal_scanout;

static void record_presented_cue(void);

static void acknowledge_presented_frame(lv_event_t *event)
{
    record_presented_cue();
    player_display_presented(song_characters_ready ? pending_display_visit : 0);
    if (pending_full_speed) {
        display_board_full_speed();
        normal_scanout = true;
    }
}
typedef struct {
    int visit;
    double cue, position, preparation_ms;
    int64_t timestamp;
    bool changed, cached, prelayout;
    unsigned work_kind;
    unsigned scale, future_scale, sync_builds, jobs, cache_bytes;
    double advance_ms, speed;
} cue_metric_t;
static QueueHandle_t cue_metrics;
static cue_metric_t pending_cue;
static bool pending_cue_ready;
static void record_presented_cue(void)
{
    if (!pending_cue_ready || !cue_metrics) return;
    pending_cue_ready = false;
    const int64_t ready = esp_timer_get_time();
    pending_cue.position += pending_cue.speed * (ready - pending_cue.timestamp) / 1000000.;
    pending_cue.preparation_ms = (ready - pending_cue.timestamp) / 1000.;
    pending_cue.work_kind = 4;
    xQueueSend(cue_metrics, &pending_cue, 0);
}

static void log_cue_metrics(void *unused)
{
    cue_metric_t metric;
    for (;;) {
        if (xQueueReceive(cue_metrics, &metric, portMAX_DELAY) != pdTRUE) continue;
        if (metric.work_kind == 4) {
            const double delta_ms = (metric.position-metric.cue)*1000.;
            ESP_LOGI(TAG, "Lyric refresh-complete cue=%.3f raw_delta_ms=%.1f advance_ms=%.1f intrinsic_ms=%.1f render_ms=%.1f",
                metric.cue, delta_ms, metric.advance_ms,
                (metric.speed > 0 ? delta_ms/metric.speed : delta_ms) + metric.advance_ms,
                metric.preparation_ms);
            continue;
        }
        if (metric.work_kind) {
            ESP_LOGI(TAG, "Render profile kind=%u work_ms=%.1f cue=%.3f",
                metric.work_kind, metric.preparation_ms, metric.cue);
            continue;
        }
        if (metric.changed) ESP_LOGI(TAG,
            "Lyric visit=%d cue=%.3fs rendered=%.3fs delta_ms=%.0f uptime_us=%lld",
            metric.visit, metric.cue, metric.position, (metric.position-metric.cue)*1000,
            (long long)metric.timestamp);
        ESP_LOGI(TAG, "Lyric preparation %.1f ms, cached=%d prelayout=%d scale=%u future_scale=%u sync=%u jobs=%u cache=%u",
            metric.preparation_ms, metric.cached, metric.prelayout, metric.scale, metric.future_scale,
            metric.sync_builds, metric.jobs, metric.cache_bytes);
    }
}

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
    uint8_t clock_mode = 0;
    if (nvs_get_u8(store, "clock_mode", &clock_mode) == ESP_OK &&
        (clock_mode & 0x0f) <= CLOCK_HIDDEN && (clock_mode >> 4) <= CLOCK_ANALOG) {
        clock_corner = clock_mode & 0x0f;
        clock_style = clock_mode >> 4;
    }
    uint8_t rotation = 0;
    upside_down = nvs_get_u8(store, "upside_down", &rotation) == ESP_OK && rotation == 1;
    uint32_t saved_colors[HEADER_COLOR_COUNT];
    size_t colors_size = sizeof(saved_colors);
    if (nvs_get_blob(store, "header_colors", saved_colors, &colors_size) == ESP_OK &&
        colors_size == sizeof(saved_colors)) {
        memcpy(header_colors, saved_colors, sizeof(header_colors));
    }
    size_t theme_size = sizeof(last_shared_header);
    if (nvs_get_blob(store, "header_seen", &last_shared_header, &theme_size) != ESP_OK ||
        theme_size != sizeof(last_shared_header)) last_shared_header = (swarm_header_theme_t){0};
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

static esp_err_t write_settings(const display_settings_t *next, bool rotate, bool display_changed,
                                uint8_t corner, uint8_t style)
{
    nvs_handle_t store;
    esp_err_t result = nvs_open("paf_display", NVS_READWRITE, &store);
    if (result != ESP_OK) return result;
    if (display_changed) result = nvs_set_blob(store, "settings_v2", next, sizeof(*next));
    if (result == ESP_OK && rotate != upside_down) result = nvs_set_u8(store, "upside_down", rotate);
    if (result == ESP_OK && (corner != clock_corner || style != clock_style))
        result = nvs_set_u8(store, "clock_mode", (style << 4) | corner);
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
    if (!settings_screen) create_settings_screen();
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
    lv_dropdown_set_selected(clock_corner_picker, clock_corner);
    lv_dropdown_set_selected(clock_style_picker, clock_style);
    if (upside_down) lv_obj_add_state(orientation_switch, LV_STATE_CHECKED);
    else lv_obj_remove_state(orientation_switch, LV_STATE_CHECKED);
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
    const bool rotate = lv_obj_has_state(orientation_switch, LV_STATE_CHECKED);
    const uint8_t corner = lv_dropdown_get_selected(clock_corner_picker);
    const uint8_t style = lv_dropdown_get_selected(clock_style_picker);
    const bool display_changed = strcmp(next.ssid, settings.ssid) ||
        strcmp(next.password, settings.password) || strcmp(next.address, settings.address) ||
        next.background != settings.background || next.text != settings.text ||
        next.highlight != settings.highlight;
    if (write_settings(&next, rotate, display_changed, corner, style) != ESP_OK) {
        lv_label_set_text(settings_note, "Settings could not be saved. Try again.");
        return;
    }
    if (!display_changed && rotate == upside_down) {
        clock_corner = corner;
        clock_style = style;
        apply_clock_layout();
        close_settings(event);
        return;
    }
    lv_obj_add_state(lv_event_get_target_obj(event), LV_STATE_DISABLED);
    lv_label_set_text(settings_note, "Saved. Restarting...");
    lv_timer_create(restart_after_save, 350, NULL);
}

static void keyboard_finished(lv_event_t *event)
{
    lv_obj_t *keys = lv_event_get_target_obj(event);
    lv_keyboard_set_textarea(keys, NULL);
    lv_obj_add_flag(keys, LV_OBJ_FLAG_HIDDEN);
}

static void open_keyboard(lv_event_t *event)
{
    lv_obj_t *field = lv_event_get_target_obj(event);
    lv_obj_t *keys = lv_screen_active() == header_settings_screen ? header_keyboard : keyboard;
    lv_keyboard_set_mode(keys, field == address_input ? LV_KEYBOARD_MODE_NUMBER : LV_KEYBOARD_MODE_TEXT_LOWER);
    lv_keyboard_set_textarea(keys, field);
    lv_obj_remove_flag(keys, LV_OBJ_FLAG_HIDDEN);
}

static lv_obj_t *make_field(lv_obj_t *parent, const char *label, int x, int y, uint32_t length, const char *accepted)
{
    make_label(parent, label, &lv_font_montserrat_20, 0xc7d4e5, x, y);
    lv_obj_t *field = lv_textarea_create(parent);
    lv_obj_set_pos(field, x, y + 28);
    lv_obj_set_size(field, 454, 48);
    lv_obj_set_style_text_font(field, &lv_font_montserrat_20, 0);
    lv_textarea_set_one_line(field, true);
    lv_textarea_set_max_length(field, length);
    if (accepted) lv_textarea_set_accepted_chars(field, accepted);
    lv_obj_add_event_cb(field, open_keyboard, LV_EVENT_CLICKED, NULL);
    return field;
}

static void update_metadata_label(lv_obj_t *label, const char *text);
static void create_header_settings(void);

static bool store_header_colors(const uint32_t *colors, const swarm_header_theme_t *shared)
{
    nvs_handle_t store;
    if (nvs_open("paf_display", NVS_READWRITE, &store) != ESP_OK) return false;
    esp_err_t result = nvs_set_blob(store, "header_colors", colors, sizeof(header_colors));
    if (result == ESP_OK && shared) result = nvs_set_blob(store, "header_seen", shared, sizeof(*shared));
    if (result == ESP_OK) result = nvs_commit(store);
    nvs_close(store);
    if (result != ESP_OK) return false;
    if (shared) last_shared_header = *shared;
    memcpy(header_colors, colors, sizeof(header_colors));
    lv_obj_set_style_text_color(track_label, lv_color_hex(colors[HEADER_TRACK]), 0);
    lv_obj_set_style_text_color(album_label, lv_color_hex(colors[HEADER_ALBUM]), 0);
    lv_obj_set_style_text_color(clock_label, lv_color_hex(colors[HEADER_CLOCK]), 0);
    if (clock_face) {
        lv_obj_set_style_border_color(clock_face, lv_color_hex(colors[HEADER_CLOCK]), 0);
        lv_obj_invalidate(clock_face);
    }
    plain_title[0] = '\0';
    update_metadata_label(track_label, current.title);
    return true;
}

static void open_header_colors(lv_event_t *event)
{
    if (!header_settings_screen) create_header_settings();
    for (unsigned i = 0; i < HEADER_COLOR_COUNT; ++i) set_hex_field(header_inputs[i], header_colors[i]);
    lv_label_set_text(header_note, "");
    lv_keyboard_set_textarea(header_keyboard, NULL);
    lv_obj_add_flag(header_keyboard, LV_OBJ_FLAG_HIDDEN);
    lv_screen_load(header_settings_screen);
}

static void close_header_colors(lv_event_t *event)
{
    lv_keyboard_set_textarea(header_keyboard, NULL);
    lv_screen_load(settings_screen);
}

static bool read_header_colors(uint32_t colors[HEADER_COLOR_COUNT])
{
    for (unsigned i = 0; i < HEADER_COLOR_COUNT; ++i) {
        if (!parse_color(lv_textarea_get_text(header_inputs[i]), &colors[i])) {
            lv_label_set_text(header_note, "Enter a six-digit hex color in every field.");
            return false;
        }
    }
    return true;
}

static void apply_local_header(lv_event_t *event)
{
    uint32_t colors[HEADER_COLOR_COUNT];
    if (read_header_colors(colors)) {
        lv_label_set_text(header_note, store_header_colors(colors, NULL) ?
                          "Saved on this display." : "Could not save the colors.");
    }
}

static void close_header_confirmation(lv_event_t *event)
{
    lv_msgbox_close(header_confirmation);
    header_confirmation = NULL;
}

static void confirm_shared_header(lv_event_t *event)
{
    uint32_t colors[HEADER_COLOR_COUNT];
    close_header_confirmation(event);
    if (!read_header_colors(colors)) return;
    swarm_header_theme_t published;
    if (!store_header_colors(colors, NULL)) {
        lv_label_set_text(header_note, "Could not save the colors.");
    } else if (!swarm_header_publish(colors, &published)) {
        lv_label_set_text(header_note, "Saved here. The swarm is unavailable.");
    } else {
        const bool saved = store_header_colors(colors, &published);
        lv_label_set_text(header_note, saved ? "Shared with the swarm." : "Shared. Could not save sync status.");
    }
}

static void ask_shared_header(lv_event_t *event)
{
    uint32_t colors[HEADER_COLOR_COUNT];
    if (header_confirmation || !read_header_colors(colors)) return;
    header_confirmation = lv_msgbox_create(NULL);
    lv_msgbox_add_title(header_confirmation, "Apply colors to the swarm?");
    lv_msgbox_add_text(header_confirmation, "These colors will replace the header colors on the other displays.");
    lv_obj_add_event_cb(lv_msgbox_add_footer_button(header_confirmation, "Cancel"),
                        close_header_confirmation, LV_EVENT_CLICKED, NULL);
    lv_obj_add_event_cb(lv_msgbox_add_footer_button(header_confirmation, "Apply to all"),
                        confirm_shared_header, LV_EVENT_CLICKED, NULL);
    lv_obj_center(header_confirmation);
}

static void create_header_settings(void)
{
    header_settings_screen = lv_obj_create(NULL);
    lv_obj_remove_flag(header_settings_screen, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_style_bg_color(header_settings_screen, lv_color_hex(0x101620), 0);
    make_label(header_settings_screen, "Header colors", &lv_font_montserrat_32, 0xf3f5fa, 36, 32);
    make_button(header_settings_screen, "Back", 882, 24, 104, close_header_colors);
    const char *labels[] = {"Band", "Track", "Album", "Clock"};
    for (unsigned i = 0; i < HEADER_COLOR_COUNT; ++i) {
        header_inputs[i] = make_field(header_settings_screen, labels[i], i % 2 ? 532 : 36,
                                      i < 2 ? 93 : 179, 7, "#0123456789abcdefABCDEF");
    }
    make_button(header_settings_screen, "Apply to this display", 36, 273, 270, apply_local_header);
    make_button(header_settings_screen, "Apply to all displays", 326, 273, 270, ask_shared_header);
    header_note = make_label(header_settings_screen, "", &lv_font_montserrat_20, 0x8ef3cd, 36, 344);
    header_keyboard = lv_keyboard_create(header_settings_screen);
    lv_obj_set_size(header_keyboard, SCREEN_WIDTH, 210);
    lv_obj_align(header_keyboard, LV_ALIGN_BOTTOM_MID, 0, 0);
    lv_obj_add_event_cb(header_keyboard, keyboard_finished, LV_EVENT_READY, NULL);
    lv_obj_add_event_cb(header_keyboard, keyboard_finished, LV_EVENT_CANCEL, NULL);
    lv_obj_add_flag(header_keyboard, LV_OBJ_FLAG_HIDDEN);
}

static lv_obj_t *make_clock_picker(const char *label, const char *options, int x)
{
    make_label(settings_screen, label, &lv_font_montserrat_20, 0xc7d4e5, x, 414);
    lv_obj_t *picker = lv_dropdown_create(settings_screen);
    lv_obj_set_pos(picker, x, 444);
    lv_obj_set_width(picker, 300);
    lv_obj_set_style_text_font(picker, &lv_font_montserrat_20, 0);
    lv_dropdown_set_options(picker, options);
    lv_dropdown_set_dir(picker, LV_DIR_TOP);
    lv_obj_set_style_text_font(lv_dropdown_get_list(picker), &lv_font_montserrat_20, LV_PART_MAIN);
    return picker;
}

static void ask_player_firmware_update(lv_event_t *event)
{
    lv_label_set_text(settings_note, player_request_firmware_update()
        ? "Update request queued; waiting for PAFPlayer."
        : "Update request queue is busy. Please try again.");
}

static void create_settings_screen(void)
{
    settings_screen = lv_obj_create(NULL);
    lv_obj_remove_flag(settings_screen, LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_style_bg_color(settings_screen, lv_color_hex(0x101620), 0);
    make_label(settings_screen, "Display settings", &lv_font_montserrat_32, 0xf3f5fa, 36, 32);
    make_button(settings_screen, "Back", 748, 24, 104, close_settings);
    make_button(settings_screen, "Save", 870, 24, 116, save_settings);

    ssid_input = make_field(settings_screen, "Wi-Fi network name (2.4 GHz)", 36, 93, 32, NULL);
    password_input = make_field(settings_screen, "Wi-Fi password", 36, 179, 64, NULL);
    lv_textarea_set_password_mode(password_input, true);
    address_input = make_field(settings_screen, "PAFPlayer PC address", 36, 265, 15, "0123456789.");
    static const char hex_keys[] = "#0123456789abcdefABCDEF";
    background_input = make_field(settings_screen, "Background color", 532, 93, 7, hex_keys);
    text_input = make_field(settings_screen, "Text color", 532, 179, 7, hex_keys);
    highlight_input = make_field(settings_screen, "Sung lyric color or Rainbow", 532, 265, 7,
                                  "#0123456789abcdefABCDEFrRiInNoOwW");

    make_label(settings_screen, "Upside-down mount (180 deg)", &lv_font_montserrat_20, 0xc7d4e5, 36, 354);
    orientation_switch = lv_switch_create(settings_screen);
    lv_obj_set_pos(orientation_switch, 337, 347);
    lv_obj_set_size(orientation_switch, 62, 34);
    make_button(settings_screen, "Header colors", 532, 345, 208, open_header_colors);
    clock_corner_picker = make_clock_picker("Clock corner",
        "Bottom left\nBottom right\nTop left\nTop right\nHidden", 36);
    clock_style_picker = make_clock_picker("Clock style", "Digital\nAnalog (ticking seconds)", 532);
    settings_note = make_label(settings_screen, "", &lv_font_montserrat_20, 0x8ef3cd, 36, 514);
    lv_obj_set_width(settings_note, 590);
    make_button(settings_screen, "Ask PAFPlayer to update", 650, 508, 336, ask_player_firmware_update);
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
    lv_timer_pause(timer);
}

static void reveal_controls(lv_event_t *event)
{
    for (unsigned i = 0; i < 6; i++) lv_obj_remove_flag(controls[i], LV_OBJ_FLAG_HIDDEN);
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

static const text_shadow_offset_t text_outline[] = {
    {-3, -1, LV_OPA_40}, {-3, 0, LV_OPA_40}, {-3, 1, LV_OPA_40},
    {3, -1, LV_OPA_40}, {3, 0, LV_OPA_40}, {3, 1, LV_OPA_40},
    {-1, -3, LV_OPA_40}, {0, -3, LV_OPA_40}, {1, -3, LV_OPA_40},
    {-1, 3, LV_OPA_40}, {0, 3, LV_OPA_40}, {1, 3, LV_OPA_40},
    {-2, -2, LV_OPA_80}, {2, -2, LV_OPA_80}, {-2, 2, LV_OPA_80}, {2, 2, LV_OPA_80},
    {-2, 0, LV_OPA_COVER}, {2, 0, LV_OPA_COVER}, {0, -2, LV_OPA_COVER}, {0, 2, LV_OPA_COVER},
};

typedef enum { LYRIC_LIVE, LYRIC_UNSUNG, LYRIC_SUNG } lyric_pass_t;

typedef struct {
    uint32_t codepoint;
    uint8_t *memory;
    lv_image_dsc_t outline, fill;
    lv_point_t outline_offset, fill_offset;
    unsigned scale, memory_bytes;
} cached_glyph_t;
static cached_glyph_t *prepared_glyphs;
static unsigned prepared_glyph_count;
static size_t prepared_glyph_bytes;
static lv_obj_t *glyph_canvas;

static cached_glyph_t *prepare_glyph(uint32_t codepoint)
{
    if (!prepared_glyphs) {
        prepared_glyphs = heap_caps_calloc(512, sizeof(*prepared_glyphs), MALLOC_CAP_SPIRAM);
        if (!prepared_glyphs) return NULL;
    }
    for (unsigned i = 0; i < prepared_glyph_count; ++i) {
        if (prepared_glyphs[i].codepoint == codepoint) return &prepared_glyphs[i];
    }
    if (prepared_glyph_count >= 512) return NULL;
    const int width = lv_font_get_glyph_width(&lv_font_montserrat_48, codepoint, 0) + 2 * TEXT_HALO_PAD;
    const int height = lv_font_montserrat_48.line_height + 2 * TEXT_HALO_PAD;
    const unsigned stride = lv_draw_buf_width_to_stride(width, LV_COLOR_FORMAT_L8);
    const size_t span = (stride * height + 63) & ~(size_t)63;
    if (prepared_glyph_bytes + span * 2 > 1536 * 1024) return NULL;
    uint8_t *memory = heap_caps_aligned_alloc(64, span * 2, MALLOC_CAP_SPIRAM);
    if (!memory) return NULL;
    if (!glyph_canvas) {
        glyph_canvas = lv_canvas_create(lyrics_screen);
        lv_obj_add_flag(glyph_canvas, LV_OBJ_FLAG_HIDDEN);
    }
    lv_draw_label_dsc_t dsc;
    lv_draw_label_dsc_init(&dsc);
    dsc.font = &lv_font_montserrat_48;
    lv_layer_t layer;
    lv_canvas_set_buffer(glyph_canvas, memory, width, height, LV_COLOR_FORMAT_L8);
    lv_canvas_fill_bg(glyph_canvas, lv_color_black(), LV_OPA_COVER);
    lv_canvas_init_layer(glyph_canvas, &layer);
    dsc.color = lv_color_white();
    for (unsigned i = 0; i < sizeof(text_outline) / sizeof(text_outline[0]); ++i) {
        const lv_point_t point = {TEXT_HALO_PAD + text_outline[i].x, TEXT_HALO_PAD + text_outline[i].y};
        dsc.opa = text_outline[i].opacity;
        lv_draw_character(&layer, &dsc, &point, codepoint);
    }
    lv_canvas_finish_layer(glyph_canvas, &layer);
    text_halo_apply(memory, width, height, stride);
    cached_glyph_t *glyph = &prepared_glyphs[prepared_glyph_count++];
    glyph->codepoint = codepoint;
    glyph->memory = memory;
    glyph->outline = *lv_canvas_get_image(glyph_canvas);
    glyph->outline.header.cf = LV_COLOR_FORMAT_A8;
    glyph->outline.data = memory;
    lv_canvas_set_buffer(glyph_canvas, memory + span, width, height, LV_COLOR_FORMAT_L8);
    lv_canvas_fill_bg(glyph_canvas, lv_color_black(), LV_OPA_COVER);
    lv_canvas_init_layer(glyph_canvas, &layer);
    dsc.color = lv_color_white();
    dsc.opa = LV_OPA_COVER;
    const lv_point_t origin = {TEXT_HALO_PAD, TEXT_HALO_PAD};
    lv_draw_character(&layer, &dsc, &origin, codepoint);
    lv_canvas_finish_layer(glyph_canvas, &layer);
    glyph->fill = *lv_canvas_get_image(glyph_canvas);
    glyph->fill.header.cf = LV_COLOR_FORMAT_A8;
    glyph->fill.data = memory + span;
    glyph->outline_offset = glyph->fill_offset = (lv_point_t){-TEXT_HALO_PAD, -TEXT_HALO_PAD};
    glyph->memory_bytes = span * 2;
    // Compact both masks in place; empty canvas margins must not consume the
    // RAM needed to receive the next cover and prepare the next lyric.
    const uint8_t *source_masks[2] = {memory, memory + span};
    lv_image_dsc_t *masks[2] = {&glyph->outline, &glyph->fill};
    lv_point_t *offsets[2] = {&glyph->outline_offset, &glyph->fill_offset};
    size_t packed_total = 0;
    for (unsigned n = 0; n < 2; ++n) {
        alpha_box_t ink;
        if (!alpha_bounds(source_masks[n], width, height, stride, &ink))
            ink = (alpha_box_t){0, 0, 1, 1};
        const int left = LV_MAX(0, ink.x - 1), top = LV_MAX(0, ink.y - 1);
        const unsigned w = LV_MIN(width, ink.x + (int)ink.width + 1) - left;
        const unsigned h = LV_MIN(height, ink.y + (int)ink.height + 1) - top;
        const unsigned pitch = (w + 3) & ~3u;
        for (unsigned y = 0; y < h; ++y) {
            uint8_t *dest = memory + packed_total + y * pitch;
            memmove(dest, source_masks[n] + (y + top) * stride + left, w);
            memset(dest + w, 0, pitch - w);
        }
        masks[n]->header.w = w; masks[n]->header.h = h;
        masks[n]->header.stride = pitch; masks[n]->data_size = pitch * h;
        masks[n]->data = memory + packed_total;
        *offsets[n] = (lv_point_t){left - TEXT_HALO_PAD, top - TEXT_HALO_PAD};
        packed_total += (pitch * h + 63) & ~(size_t)63;
    }
    const size_t fill_offset = glyph->fill.data - memory;
    uint8_t *packed = heap_caps_realloc(memory, packed_total, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (packed) {
        glyph->memory = packed; glyph->outline.data = packed;
        glyph->fill.data = packed + fill_offset; glyph->memory_bytes = packed_total;
    }
    prepared_glyph_bytes += glyph->memory_bytes;
    return glyph;
}

typedef struct {
    cached_glyph_t glyph;
    unsigned used;
    bool future;
} scaled_glyph_t;
static scaled_glyph_t *scaled_cache;
static char *scaled_future_text;
static unsigned scaled_future_scale, scaled_bytes, scaled_generation;
enum { SCALED_GLYPH_COUNT = 64, SCALED_GLYPH_LIMIT = 448 * 1024 };

static bool scaled_is_pinned(const cached_glyph_t *p)
{
    for (unsigned i = 0; i < glyph_count; ++i) if (glyphs[i].prepared == p) return true;
    return false;
}

static void drop_scaled(scaled_glyph_t *entry)
{
    lv_image_cache_drop(&entry->glyph.outline); lv_image_header_cache_drop(&entry->glyph.outline);
    lv_image_cache_drop(&entry->glyph.fill); lv_image_header_cache_drop(&entry->glyph.fill);
    scaled_bytes -= entry->glyph.memory_bytes;
    free(entry->glyph.memory);
    memset(entry, 0, sizeof(*entry));
}

typedef struct {
    const cached_glyph_t *base;
    uint32_t cp;
    unsigned scale, total, pending_index;
    alpha_box_t boxes[2];
    unsigned strides[2], spans[2];
} scaled_job_t;
typedef struct { cached_glyph_t glyph; unsigned pending_index; } scaled_result_t;
typedef struct { uint32_t cp; unsigned scale, bytes; bool active; } scaled_pending_t;
static scaled_pending_t *scaled_pending;
static QueueHandle_t scale_jobs, scale_results;
static unsigned pending_bytes, pending_count, synchronous_builds;
static bool scale_worker_started;

static bool make_scaled_plan(cached_glyph_t *base, uint32_t cp, unsigned scale, scaled_job_t *job)
{
    *job = (scaled_job_t){.base = base, .cp = cp, .scale = scale};
    const lv_image_dsc_t *sources[2] = {&base->outline, &base->fill};
    const lv_point_t origins[2] = {base->outline_offset, base->fill_offset};
    for (unsigned n = 0; n < 2; ++n) {
        job->boxes[n] = alpha_scaled_box(sources[n]->data, sources[n]->header.w, sources[n]->header.h,
            sources[n]->header.stride, origins[n].x, origins[n].y, scale);
        job->strides[n] = (job->boxes[n].width + 3) & ~3u;
        job->spans[n] = (job->strides[n] * job->boxes[n].height + 63) & ~63u;
        job->total += job->spans[n];
    }
    return job->total <= SCALED_GLYPH_LIMIT;
}

// Pure raster math and private buffers only: this worker never touches LVGL objects or caches.
static cached_glyph_t build_scaled_job(const scaled_job_t *job)
{
    uint8_t *memory = heap_caps_aligned_alloc(64, job->total, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    cached_glyph_t result = {.codepoint = job->cp, .scale = job->scale,
        .memory = memory, .memory_bytes = job->total};
    if (!memory) return result;
    const lv_image_dsc_t *sources[2] = {&job->base->outline, &job->base->fill};
    const lv_point_t origins[2] = {job->base->outline_offset, job->base->fill_offset};
    lv_image_dsc_t *outputs[2] = {&result.outline, &result.fill};
    for (unsigned n = 0, offset = 0; n < 2; ++n) {
        alpha_scale_into(sources[n]->data, sources[n]->header.w, sources[n]->header.h,
            sources[n]->header.stride, origins[n].x, origins[n].y, job->scale,
            job->boxes[n], memory + offset, job->strides[n]);
        *outputs[n] = (lv_image_dsc_t){.header = {.magic = LV_IMAGE_HEADER_MAGIC,
            .cf = LV_COLOR_FORMAT_A8, .w = job->boxes[n].width, .h = job->boxes[n].height,
            .stride = job->strides[n]}, .data = memory + offset,
            .data_size = job->strides[n] * job->boxes[n].height};
        const lv_point_t origin = {job->boxes[n].x, job->boxes[n].y};
        if (n == 0) result.outline_offset = origin; else result.fill_offset = origin;
        offset += job->spans[n];
    }
    return result;
}

static void scale_worker(void *unused)
{
    scaled_job_t job;
    for (;;) {
        if (xQueueReceive(scale_jobs, &job, portMAX_DELAY) != pdTRUE) continue;
        const scaled_result_t result = {.glyph = build_scaled_job(&job), .pending_index = job.pending_index};
        xQueueSend(scale_results, &result, portMAX_DELAY);
        taskYIELD();
    }
}

static bool ensure_scaled_cache(void)
{
    if (!scaled_cache) scaled_cache = heap_caps_calloc(SCALED_GLYPH_COUNT, sizeof(*scaled_cache), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (!scaled_future_text) scaled_future_text = heap_caps_calloc(TEXT_CAPACITY, 1, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (!scaled_pending) scaled_pending = heap_caps_calloc(SCALED_GLYPH_COUNT, sizeof(*scaled_pending), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (!scaled_cache || !scaled_future_text || !scaled_pending) return false;
    if (!scale_jobs) scale_jobs = xQueueCreateWithCaps(SCALED_GLYPH_COUNT, sizeof(scaled_job_t), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (!scale_results) scale_results = xQueueCreateWithCaps(SCALED_GLYPH_COUNT, sizeof(scaled_result_t), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (scale_jobs && scale_results && !scale_worker_started)
        scale_worker_started = xTaskCreatePinnedToCoreWithCaps(scale_worker, "glyph_scale", 8192,
            NULL, 6, NULL, 0, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT) == pdPASS;
    return true;
}

static scaled_glyph_t *find_scaled(uint32_t cp, unsigned scale, bool future)
{
    if (!scaled_cache) return NULL;
    for (unsigned i = 0; i < SCALED_GLYPH_COUNT; ++i) {
        scaled_glyph_t *e = &scaled_cache[i];
        if (e->glyph.memory && e->glyph.codepoint == cp && e->glyph.scale == scale) {
            e->used = ++scaled_generation;
            if (future) e->future = true;
            return e;
        }
    }
    return NULL;
}

static bool scaled_room(unsigned bytes)
{
    for (;;) {
        unsigned used = pending_count;
        for (unsigned i = 0; i < SCALED_GLYPH_COUNT; ++i) if (scaled_cache[i].glyph.memory) ++used;
        if (used < SCALED_GLYPH_COUNT && scaled_bytes + pending_bytes + bytes <= SCALED_GLYPH_LIMIT) return true;
        scaled_glyph_t *oldest = NULL;
        for (unsigned i = 0; i < SCALED_GLYPH_COUNT; ++i) {
            scaled_glyph_t *e = &scaled_cache[i];
            if (!e->glyph.memory || e->future || scaled_is_pinned(&e->glyph)) continue;
            if (!oldest || e->used < oldest->used) oldest = e;
        }
        if (!oldest) return false;
        drop_scaled(oldest);
    }
}

static bool scaled_future_wants(uint32_t cp, unsigned scale)
{
    if (!scaled_future_text || scale != scaled_future_scale) return false;
    for (uint32_t byte = 0; scaled_future_text[byte];)
        if (lv_text_encoded_next(scaled_future_text, &byte) == cp) return true;
    return false;
}

static cached_glyph_t *publish_scaled(cached_glyph_t value, bool future)
{
    if (!value.memory) return NULL;
    scaled_glyph_t *hit = find_scaled(value.codepoint, value.scale, future);
    if (hit) { free(value.memory); return &hit->glyph; }
    if (!scaled_room(value.memory_bytes)) { free(value.memory); return NULL; }
    for (unsigned i = 0; i < SCALED_GLYPH_COUNT; ++i) if (!scaled_cache[i].glyph.memory) {
        scaled_cache[i] = (scaled_glyph_t){.glyph = value, .future = future, .used = ++scaled_generation};
        scaled_bytes += value.memory_bytes;
        return &scaled_cache[i].glyph;
    }
    free(value.memory);
    return NULL;
}

static void harvest_scaled(void)
{
    if (!scale_results) return;
    scaled_result_t result;
    while (xQueueReceive(scale_results, &result, 0) == pdTRUE) {
        scaled_pending_t *p = &scaled_pending[result.pending_index];
        pending_bytes -= p->bytes; --pending_count; p->active = false;
        publish_scaled(result.glyph, scaled_future_wants(result.glyph.codepoint, result.glyph.scale));
    }
}

static cached_glyph_t *scaled_glyph(uint32_t cp, unsigned scale, bool create, bool future)
{
    cached_glyph_t *base = prepare_glyph(cp);
    if (!base || scale == 256) return base;
    if (create && !ensure_scaled_cache()) return NULL;
    scaled_glyph_t *hit = find_scaled(cp, scale, future);
    if (hit) return &hit->glyph;
    if (!create) return NULL;
    scaled_job_t job;
    if (!make_scaled_plan(base, cp, scale, &job) || !scaled_room(job.total)) return NULL;
    ++synchronous_builds;
    return publish_scaled(build_scaled_job(&job), future);
}

static bool queue_scaled(uint32_t cp, unsigned scale)
{
    if (!scale_worker_started) return false;
    for (unsigned i = 0; i < SCALED_GLYPH_COUNT; ++i)
        if (scaled_pending[i].active && scaled_pending[i].cp == cp && scaled_pending[i].scale == scale) return true;
    cached_glyph_t *base = prepare_glyph(cp);
    scaled_job_t job;
    if (!base || !make_scaled_plan(base, cp, scale, &job) || !scaled_room(job.total)) return false;
    for (unsigned i = 0; i < SCALED_GLYPH_COUNT; ++i) if (!scaled_pending[i].active) {
        job.pending_index = i;
        scaled_pending[i] = (scaled_pending_t){.active = true, .cp = cp, .scale = scale, .bytes = job.total};
        pending_bytes += job.total; ++pending_count;
        if (xQueueSend(scale_jobs, &job, 0) == pdTRUE) return true;
        pending_bytes -= job.total; --pending_count; scaled_pending[i].active = false;
        return false;
    }
    return false;
}

static bool prepare_scaled_future(const char *text, unsigned scale)
{
    if (!ensure_scaled_cache()) return false;
    harvest_scaled();
    if (strcmp(scaled_future_text, text) || scaled_future_scale != scale) {
        strcpy(scaled_future_text, text); scaled_future_scale = scale;
        for (unsigned i = 0; i < SCALED_GLYPH_COUNT; ++i) scaled_cache[i].future = false;
        for (uint32_t byte = 0; text[byte];) {
            const uint32_t cp = lv_text_encoded_next(text, &byte);
            if (cp > ' ') scaled_glyph(cp, scale, false, true);
        }
    }
    const int64_t before = esp_timer_get_time();
    bool complete = true;
    for (uint32_t byte = 0; text[byte];) {
        const uint32_t cp = lv_text_encoded_next(text, &byte);
        if (cp <= ' ' || scaled_glyph(cp, scale, false, true)) continue;
        complete = false;
        queue_scaled(cp, scale);
        if (esp_timer_get_time() - before > 6000) break;
    }
    return complete;
}

static void draw_prepared_glyph(lv_layer_t *layer, const cached_glyph_t *glyph,
                               const lv_point_t *position, lv_color_t color, bool outline)
{
    lv_draw_image_dsc_t image;
    lv_draw_image_dsc_init(&image);
    image.scale_x = image.scale_y = glyph->scale ? 256 : rendered_scale;
    image.pivot = (lv_point_t){0, 0};
    const lv_image_dsc_t *sources[2] = {&glyph->outline, &glyph->fill};
    const lv_point_t offsets[2] = {glyph->outline_offset, glyph->fill_offset};
    for (unsigned n = outline ? 0 : 1; n < 2; ++n) {
        const int x = position->x + (glyph->scale ? offsets[n].x : offsets[n].x * rendered_scale / 256);
        const int y = position->y + (glyph->scale ? offsets[n].y : offsets[n].y * rendered_scale / 256);
        const lv_area_t area = {x, y, x + sources[n]->header.w - 1, y + sources[n]->header.h - 1};
        image.src = sources[n]; image.recolor = n == 0 ? lv_color_black() : color;
        image.recolor_opa = LV_OPA_COVER;
        lv_draw_image(layer, &image, &area);
    }
}

static void prepare_song_characters(void)
{
    static int visit;
    static unsigned cursor;
    if (current.state != TRACK_ACTIVE) return;
    if (visit != current.track_visit) {
        visit = current.track_visit;
        cursor = 0;
        song_characters_ready = false;
        ESP_LOGI(TAG, "Cached song timeline: %u cues", song_cache_count(visit));
    }
    const uint32_t cp = song_cache_character(visit, cursor);
    if (cp) {
        prepare_glyph(cp);
        text_shadow_prepare_character(&lv_font_montserrat_32, cp);
        ++cursor;
    } else {
        song_characters_ready = true;
    }
}

static void draw_lyric_glyphs(lv_layer_t *layer, int x0, int y0, lyric_pass_t pass)
{
    lv_draw_label_dsc_t dsc;
    lv_draw_label_dsc_init(&dsc);
    dsc.font = &lv_font_montserrat_48;
    const lv_area_t original_clip = layer->_clip_area;
    const bool rainbow = rendered_as_lyric && settings.highlight == HIGHLIGHT_RAINBOW;
    const lv_color_t text_color = lv_color_hex(settings.text);
    const lv_color_t highlight_color = lv_color_hex(settings.highlight & 0xffffff);
    for (unsigned i = 0; i < glyph_count; i++) {
        if (glyphs[i].codepoint <= ' ') continue;
        const lv_point_t pos = {x0 + glyphs[i].pos.x, y0 + glyphs[i].pos.y};
        const int pad = (TEXT_HALO_PAD + 2) * rendered_scale / 256 + 2;
        if (pos.x + (int)glyphs[i].advance + pad < original_clip.x1 || pos.x - pad > original_clip.x2 ||
            pos.y + lv_font_montserrat_48.line_height * rendered_scale / 256 + pad < original_clip.y1 ||
            pos.y - pad > original_clip.y2) continue;
        cached_glyph_t *prepared = glyphs[i].prepared;
        if (!prepared && pass != LYRIC_LIVE) prepared = prepare_glyph(glyphs[i].codepoint);
        const unsigned fill = rendered_edge > glyphs[i].start ? rendered_edge - glyphs[i].start : 0;
        if (pass != LYRIC_SUNG && !prepared) {
            dsc.color = lv_color_black();
            for (unsigned n = 0; n < sizeof(text_outline) / sizeof(text_outline[0]); ++n) {
                const lv_point_t edge = {pos.x + text_outline[n].x, pos.y + text_outline[n].y};
                dsc.opa = text_outline[n].opacity;
                lv_draw_character(layer, &dsc, &edge, glyphs[i].codepoint);
            }
        }
        dsc.opa = LV_OPA_COVER;
        const uint16_t hue = i * 300 / glyph_count;
        const lv_color_t sung_color = rainbow ? lv_color_hsv_to_rgb(hue, 75, 100) : highlight_color;
        const lv_color_t unsung_color = rainbow ? lv_color_hsv_to_rgb(hue, 75, 59) : text_color;
        const bool fully_sung = pass == LYRIC_SUNG ||
            (pass == LYRIC_LIVE && rendered_as_lyric && fill >= glyphs[i].advance);
        dsc.color = fully_sung ? sung_color : unsung_color;
        if (prepared) draw_prepared_glyph(layer, prepared, &pos, dsc.color, pass != LYRIC_SUNG);
        else lv_draw_character(layer, &dsc, &pos, glyphs[i].codepoint);
        if (pass == LYRIC_LIVE && rendered_as_lyric && fill && fill < glyphs[i].advance) {
            int boundary = pos.x + (int)fill - 1;
            if (boundary >= original_clip.x1) {
                if (boundary < original_clip.x2) layer->_clip_area.x2 = boundary;
                dsc.color = sung_color;
                if (prepared) draw_prepared_glyph(layer, prepared, &pos, dsc.color, false);
                else lv_draw_character(layer, &dsc, &pos, glyphs[i].codepoint);
                layer->_clip_area = original_clip;
            }
        }
    }
    if (pass == LYRIC_SUNG) return;
    for (unsigned i = 0; i < emoji_run_count; i++) {
        const int x = x0 + emoji_runs[i].pos.x;
        const int y = y0 + emoji_runs[i].pos.y;
        lv_area_t area = {x, y, x + FRAME_EMOJI_SIZE - 1, y + FRAME_EMOJI_SIZE - 1};
        lv_draw_image_dsc_t image;
        lv_draw_image_dsc_init(&image);
        image.src = &emoji_sprites[emoji_runs[i].icon];
        image.scale_x = image.scale_y = rendered_scale;
        image.pivot = (lv_point_t){0, 0};
        lv_draw_image(layer, &image, &area);
    }
}

static void prepare_line_glyphs(void)
{
    lyric_bitmap_ready = rendered_as_lyric;
    prepared_native_size = rendered_as_lyric;
    if (scaled_cache && scaled_future_text &&
            (strcmp(scaled_future_text, rendered_line) || scaled_future_scale != rendered_scale))
        for (unsigned n = 0; n < SCALED_GLYPH_COUNT; ++n) scaled_cache[n].future = false;
    for (unsigned i = 0; i < glyph_count; ++i) {
        cached_glyph_t *bitmap = NULL;
        if (glyphs[i].codepoint > ' ') {
            if (rendered_as_lyric) bitmap = scaled_glyph(glyphs[i].codepoint, rendered_scale, true, false);
            if (!bitmap) bitmap = prepare_glyph(glyphs[i].codepoint);
            if (!bitmap) lyric_bitmap_ready = false;
            if (!bitmap || (rendered_scale != 256 && bitmap->scale != (unsigned)rendered_scale)) prepared_native_size = false;
        }
        glyphs[i].prepared = bitmap;
    }
}

static void draw_lyrics(lv_event_t *event)
{
    lv_area_t box;
    lv_obj_get_coords(line_group, &box);
    lv_layer_t *layer = lv_event_get_layer(event);
    draw_lyric_glyphs(layer, box.x1, box.y1, LYRIC_LIVE);
}

static void invalidate_highlight_strip(unsigned before, unsigned after)
{
    const unsigned low = LV_MIN(before, after);
    const unsigned high = LV_MAX(before, after);
    lv_area_t box;
    lv_obj_get_coords(line_group, &box);
    for (unsigned first = 0, end; first < glyph_count; first = end) {
        const unsigned start = glyphs[first].start;
        if (high <= start) break;
        for (end = first + 1; end < glyph_count && glyphs[end].pos.y == glyphs[first].pos.y; ++end) {}
        const unsigned finish = glyphs[end - 1].start + glyphs[end - 1].advance;
        if (low >= finish) continue;
        const int x = box.x1 + glyphs[first].pos.x;
        const int y = box.y1 + glyphs[first].pos.y;
        const lv_area_t dirty = {
            LV_MAX(box.x1, x + (int)(LV_MAX(low, start) - start) - 6 * rendered_scale / 256),
            LV_MAX(box.y1, y - 4 * rendered_scale / 256),
            LV_MIN(box.x2, x + (int)(LV_MIN(high, finish) - start) + 6 * rendered_scale / 256),
            LV_MIN(box.y2, y + (lv_font_montserrat_48.line_height + 6) * rendered_scale / 256),
        };
        lv_obj_invalidate_area(line_group, &dirty);
    }
}

static double highlight_position(double sampled, int64_t now)
{
    static int visit;
    static int64_t timestamp;
    static double cue_start, speed, cursor;
    const double elapsed = (now - timestamp) / 1000000.0;
    const double predicted = cursor + speed * elapsed;
    const double target = sampled;
    const double error = target - predicted;
    if (timestamp == 0 || visit != current.track_visit || cue_start != current.cue_start ||
        speed != current.speed || speed <= 0.0 || fabs(error) > 0.12) {
        cursor = target;
    } else {
        // Absorb small clock corrections gradually instead of stepping across letters.
        const double limit = elapsed * speed;
        cursor = predicted + fmax(-limit, fmin(limit, error));
    }
    visit = current.track_visit;
    cue_start = current.cue_start;
    speed = current.speed;
    timestamp = now;
    return cursor;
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
    LYRIC_TOP = 134,
    LYRIC_BOTTOM = 582,
    PREVIEW_TOP = 464,
    PREVIEW_BOTTOM = 526,
    PREVIEW_GAP = 12,
    PREVIOUS_BOTTOM = 199,
};

static void reserve_halo_bounds(lv_event_t *event)
{
    lv_event_set_ext_draw_size(event, 32);
}

static void draw_label_glow(lv_event_t *event)
{
    lv_obj_t *label = lv_event_get_current_target(event);
    const char *text = label == track_label ? plain_title : lv_label_get_text(label);
    if (!*text) return;

    lv_layer_t *layer = lv_event_get_layer(event);
    const unsigned owner = label == track_label ? 0 : label == album_label ? 1 : label == clock_label ? 2 : 3;
    const bool wrap = label == next_lyric_label || label == previous_lyric_label || label == track_label;
    if (text_shadow_draw(label, layer, text, owner, wrap)) return;
    lv_area_t bounds, clip;
    lv_obj_get_content_coords(label, &bounds);
    if (!lv_area_intersect(&clip, &bounds, &layer->_clip_area)) return;

    lv_draw_label_dsc_t glow;
    lv_draw_label_dsc_init(&glow);
    glow.base.layer = layer;
    lv_obj_init_draw_label_dsc(label, LV_PART_MAIN, &glow);
    glow.text = text;
    glow.flag = (label == next_lyric_label || label == previous_lyric_label ||
                 label == track_label) ? LV_TEXT_FLAG_NONE : LV_TEXT_FLAG_EXPAND;
    glow.color = lv_color_black();
    glow.opa = LV_OPA_COVER;
    lv_bidi_calculate_align(&glow.align, &glow.bidi_dir, text);

    const lv_area_t original_clip = layer->_clip_area;
    layer->_clip_area = clip;
    for (unsigned i = 0; i < sizeof(text_outline) / sizeof(text_outline[0]); ++i) {
        glow.ofs_x = text_outline[i].x;
        glow.ofs_y = text_outline[i].y;
        glow.opa = text_outline[i].opacity;
        lv_draw_label(layer, &glow, &bounds);
    }
    layer->_clip_area = original_clip;
}

enum { WARP_WIDTH = 128, WARP_HEIGHT = 75, WARP_PIXELS = WARP_WIDTH * WARP_HEIGHT };

static void update_retry_display(void)
{
    static unsigned previous_count;
    static unsigned phase;
    static int64_t next_frame_us;
    static uint8_t *field;
    static uint16_t *pixels;
    static uint16_t palette[256];
    static lv_image_dsc_t image = {
        .header = {.magic = LV_IMAGE_HEADER_MAGIC, .cf = LV_COLOR_FORMAT_RGB565,
                   .w = WARP_WIDTH, .h = WARP_HEIGHT, .stride = WARP_WIDTH * 2},
        .data_size = WARP_PIXELS * 2,
    };
    const unsigned count = current.retry_count;
    if (count != previous_count) {
        previous_count = count;
        if (count) {
            lv_label_set_text_fmt(retry_badge, "!%u", count);
            lv_obj_remove_flag(retry_badge, LV_OBJ_FLAG_HIDDEN);
        } else {
            lv_obj_add_flag(retry_badge, LV_OBJ_FLAG_HIDDEN);
        }
    }
    if (count <= 10) {
        lv_obj_add_flag(retry_image, LV_OBJ_FLAG_HIDDEN);
        return;
    }
    if (lv_screen_active() != lyrics_screen) return;

    const int64_t now = esp_timer_get_time();
    if (now < next_frame_us) return;
    next_frame_us = now + 200000;
    if (!field) {
        field = heap_caps_malloc(WARP_PIXELS, MALLOC_CAP_SPIRAM);
        pixels = heap_caps_malloc(image.data_size, MALLOC_CAP_SPIRAM);
        if (!field || !pixels) {
            free(field);
            free(pixels);
            field = NULL;
            pixels = NULL;
            next_frame_us = now + 5000000;
            return;
        }
        // Cache the shape. Only the palette moves between frames.
        for (int y = 0; y < WARP_HEIGHT; ++y) {
            for (int x = 0; x < WARP_WIDTH; ++x) {
                const float dx = x - WARP_WIDTH * 0.5f;
                const float dy = y - WARP_HEIGHT * 0.5f;
                const float angle = atan2f(dy, dx);
                const float radius = sqrtf(dx * dx + dy * dy);
                const int color = (int)(radius * 10 + sinf(angle * 6 + radius * 0.12f) * 42
                                      + cosf(dx * 0.19f - dy * 0.15f) * 36);
                field[y * WARP_WIDTH + x] = (uint8_t)color;
            }
        }
        for (unsigned i = 0; i < 256; ++i) {
            const unsigned band = i & 31;
            const unsigned brightness = 28 + 4 * (band < 16 ? band : 31 - band);
            palette[i] = lv_color_to_u16(lv_color_hsv_to_rgb(i * 360 / 256, 88, brightness));
        }
        image.data = (const uint8_t *)pixels;
    }
    phase += 3;
    for (unsigned i = 0; i < WARP_PIXELS; ++i) {
        pixels[i] = palette[(field[i] + phase) & 255];
    }
    if (lv_image_get_src(retry_image) != &image) lv_image_set_src(retry_image, &image);
    lv_obj_remove_flag(retry_image, LV_OBJ_FLAG_HIDDEN);
    lv_obj_invalidate(retry_image);
}

static lv_point_precise_t clock_point(lv_point_precise_t center, unsigned tick, unsigned ticks, int radius)
{
    const float angle = tick * (6.28318530718f / ticks);
    return (lv_point_precise_t){center.x + lroundf(radius * sinf(angle)),
                                center.y - lroundf(radius * cosf(angle))};
}

static void draw_clock_face(lv_event_t *event)
{
    lv_area_t area;
    lv_obj_get_coords(clock_face, &area);
    const lv_point_precise_t center = {area.x1 + CLOCK_FACE_SIZE / 2, area.y1 + CLOCK_FACE_SIZE / 2};
    lv_layer_t *layer = lv_event_get_layer(event);
    lv_draw_line_dsc_t line;
    lv_draw_line_dsc_init(&line);
    line.color = lv_color_hex(header_colors[HEADER_CLOCK]);
    for (unsigned hour = 0; hour < 12; ++hour) {
        line.width = hour % 3 == 0 ? 3 : 2;
        line.p1 = clock_point(center, hour, 12, hour % 3 == 0 ? 34 : 37);
        line.p2 = clock_point(center, hour, 12, 41);
        lv_draw_line(layer, &line);
    }

    line.round_start = true;
    line.round_end = true;
    line.p1 = center;
    line.width = 4;
    line.p2 = clock_point(center, analog_seconds % 43200, 43200, 23);
    lv_draw_line(layer, &line);
    line.width = 3;
    line.p2 = clock_point(center, analog_seconds % 3600, 3600, 33);
    lv_draw_line(layer, &line);
    line.color = lv_color_hex(0xff6985);
    line.width = 2;
    line.p2 = clock_point(center, analog_seconds % 60, 60, 39);
    lv_draw_line(layer, &line);
}

static int clock_header_inset(void)
{
    if (clock_corner != CLOCK_TOP_LEFT && clock_corner != CLOCK_TOP_RIGHT) return 0;
    return (clock_style == CLOCK_ANALOG ? CLOCK_FACE_SIZE : CLOCK_DIGITAL_WIDTH) + 8;
}

static void apply_clock_layout(void)
{
    static const lv_align_t alignments[] = {
        LV_ALIGN_BOTTOM_LEFT, LV_ALIGN_BOTTOM_RIGHT, LV_ALIGN_TOP_LEFT, LV_ALIGN_TOP_RIGHT,
    };
    const bool visible = clock_corner != CLOCK_HIDDEN;
    const bool analog = clock_style == CLOCK_ANALOG;
    const bool right = clock_corner == CLOCK_BOTTOM_RIGHT || clock_corner == CLOCK_TOP_RIGHT;
    const bool top = clock_corner == CLOCK_TOP_LEFT || clock_corner == CLOCK_TOP_RIGHT;
    if (visible) {
        const int x = right ? -CLOCK_HORIZONTAL_MARGIN : CLOCK_HORIZONTAL_MARGIN;
        lv_obj_align(clock_label, alignments[clock_corner], x, top ? 9 : -13);
        if (clock_face) lv_obj_align(clock_face, alignments[clock_corner], x, top ? 9 : -13);
    }
    lv_obj_set_style_text_align(clock_label, right ? LV_TEXT_ALIGN_RIGHT : LV_TEXT_ALIGN_LEFT, 0);
    if (visible && !analog) lv_obj_remove_flag(clock_label, LV_OBJ_FLAG_HIDDEN);
    else lv_obj_add_flag(clock_label, LV_OBJ_FLAG_HIDDEN);
    if (clock_face) {
        if (visible && analog) lv_obj_remove_flag(clock_face, LV_OBJ_FLAG_HIDDEN);
        else lv_obj_add_flag(clock_face, LV_OBJ_FLAG_HIDDEN);
    }

    const int inset = clock_header_inset();
    const int header_x = HEADER_LEFT + (clock_corner == CLOCK_TOP_LEFT ? inset : 0);
    lv_obj_set_x(track_label, header_x);
    lv_obj_set_x(album_label, header_x);
    lv_obj_set_width(track_label, HEADER_RIGHT - HEADER_LEFT - inset);
    lv_obj_set_width(album_label, HEADER_RIGHT - HEADER_LEFT - inset);
    const int retry_offset = clock_corner == CLOCK_BOTTOM_RIGHT
        ? (analog ? CLOCK_FACE_SIZE : CLOCK_DIGITAL_WIDTH) + 26 : 12;
    lv_obj_align(retry_badge, LV_ALIGN_BOTTOM_RIGHT, -retry_offset, -10);
    plain_title[0] = '\0';
    update_metadata_label(track_label, current.title);
}

static void create_clock_face(void)
{
    clock_face = lv_obj_create(lyrics_screen);
    lv_obj_remove_style_all(clock_face);
    lv_obj_remove_flag(clock_face, LV_OBJ_FLAG_CLICKABLE | LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_size(clock_face, CLOCK_FACE_SIZE, CLOCK_FACE_SIZE);
    lv_obj_set_style_radius(clock_face, LV_RADIUS_CIRCLE, 0);
    lv_obj_set_style_bg_color(clock_face, lv_color_black(), 0);
    lv_obj_set_style_bg_opa(clock_face, LV_OPA_70, 0);
    lv_obj_set_style_border_color(clock_face, lv_color_hex(header_colors[HEADER_CLOCK]), 0);
    lv_obj_set_style_border_width(clock_face, 2, 0);
    lv_obj_add_event_cb(clock_face, draw_clock_face, LV_EVENT_DRAW_MAIN_END, NULL);
    apply_clock_layout();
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
    track_label = make_label(header, "", &lv_font_montserrat_40, header_colors[HEADER_TRACK], HEADER_LEFT, TITLE_TOP);
    lv_obj_set_size(track_label, HEADER_RIGHT - HEADER_LEFT, TITLE_HEIGHT);
    lv_obj_set_style_text_line_space(track_label, 0, 0);
    lv_label_set_long_mode(track_label, LV_LABEL_LONG_WRAP);
    lv_obj_add_event_cb(track_label, draw_label_glow, LV_EVENT_DRAW_MAIN_BEGIN, NULL);
    album_label = make_label(header, "", &lv_font_montserrat_24, header_colors[HEADER_ALBUM], HEADER_LEFT, METADATA_TOP);
    lv_obj_set_size(album_label, HEADER_RIGHT - HEADER_LEFT, lv_font_montserrat_24.line_height);
    lv_label_set_long_mode(album_label, LV_LABEL_LONG_CLIP);
    lv_obj_add_event_cb(album_label, draw_label_glow, LV_EVENT_DRAW_MAIN_BEGIN, NULL);
    clock_label = make_label(lyrics_screen, "", &lv_font_montserrat_24, header_colors[HEADER_CLOCK], 0, 0);
    lv_obj_set_size(clock_label, CLOCK_DIGITAL_WIDTH, lv_font_montserrat_24.line_height);
    lv_obj_remove_flag(clock_label, LV_OBJ_FLAG_CLICKABLE | LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_align(clock_label, LV_ALIGN_BOTTOM_LEFT, CLOCK_HORIZONTAL_MARGIN, -13);
    lv_label_set_long_mode(clock_label, LV_LABEL_LONG_CLIP);
    lv_obj_add_event_cb(clock_label, draw_label_glow, LV_EVENT_DRAW_MAIN_BEGIN, NULL);

    lv_obj_t *lyric_viewport = lv_obj_create(lyrics_screen);
    lv_obj_remove_style_all(lyric_viewport);
    lv_obj_remove_flag(lyric_viewport, LV_OBJ_FLAG_SCROLLABLE | LV_OBJ_FLAG_CLICKABLE | LV_OBJ_FLAG_OVERFLOW_VISIBLE);
    lv_obj_set_size(lyric_viewport, SCREEN_WIDTH, LYRIC_BOTTOM - LYRIC_TOP);
    lv_obj_set_pos(lyric_viewport, 0, LYRIC_TOP);
    line_group = lv_obj_create(lyric_viewport);
    lv_obj_remove_style_all(line_group);
    lv_obj_remove_flag(line_group, LV_OBJ_FLAG_SCROLLABLE | LV_OBJ_FLAG_CLICKABLE);
    lv_obj_set_style_transform_pivot_x(line_group, 0, 0);
    lv_obj_set_style_transform_pivot_y(line_group, 0, 0);
    lv_obj_set_style_text_font(line_group, &lv_font_montserrat_48, 0);
    lv_obj_set_style_text_align(line_group, LV_TEXT_ALIGN_CENTER, 0);
    lv_obj_set_style_text_opa(line_group, LV_OPA_TRANSP, 0);
    lv_obj_add_event_cb(line_group, draw_lyrics, LV_EVENT_DRAW_MAIN_END, NULL);
    lv_obj_set_style_text_line_space(line_group, 9, 0);

    next_lyric_label = make_label(lyrics_screen, "", &lv_font_montserrat_32, settings.text,
                                 40, PREVIEW_TOP);
    lv_obj_set_size(next_lyric_label, SCREEN_WIDTH - 80, PREVIEW_BOTTOM - PREVIEW_TOP);
    lv_label_set_long_mode(next_lyric_label, LV_LABEL_LONG_DOT);
    lv_obj_set_style_text_align(next_lyric_label, LV_TEXT_ALIGN_CENTER, 0);
    lv_obj_set_style_pad_ver(next_lyric_label, 2, 0);
    lv_obj_set_style_pad_hor(next_lyric_label, 12, 0);
    lv_obj_add_event_cb(next_lyric_label, draw_label_glow, LV_EVENT_DRAW_MAIN_BEGIN, NULL);
    lv_obj_add_flag(next_lyric_label, LV_OBJ_FLAG_HIDDEN);
    previous_lyric_label = make_label(lyrics_screen, "", &lv_font_montserrat_32, settings.text,
                                     40, LYRIC_TOP);
    lv_obj_set_size(previous_lyric_label, SCREEN_WIDTH - 80, PREVIOUS_BOTTOM - LYRIC_TOP);
    lv_label_set_long_mode(previous_lyric_label, LV_LABEL_LONG_DOT);
    lv_obj_set_style_text_align(previous_lyric_label, LV_TEXT_ALIGN_CENTER, 0);
    lv_obj_set_style_text_opa(previous_lyric_label, LV_OPA_80, 0);
    lv_obj_add_event_cb(previous_lyric_label, draw_label_glow, LV_EVENT_DRAW_MAIN_BEGIN, NULL);
    lv_obj_add_flag(previous_lyric_label, LV_OBJ_FLAG_HIDDEN);

    lv_obj_t *halo_labels[] = {track_label, album_label, clock_label, line_group,
        next_lyric_label, previous_lyric_label};
    for (unsigned i = 0; i < sizeof(halo_labels)/sizeof(halo_labels[0]); ++i) {
        lv_obj_add_event_cb(halo_labels[i], reserve_halo_bounds, LV_EVENT_REFR_EXT_DRAW_SIZE, NULL);
        lv_obj_refresh_ext_draw_size(halo_labels[i]);
    }
    lv_obj_move_foreground(clock_label);
    retry_image = lv_image_create(lyrics_screen);
    lv_obj_remove_flag(retry_image, LV_OBJ_FLAG_CLICKABLE | LV_OBJ_FLAG_SCROLLABLE);
    lv_obj_set_size(retry_image, SCREEN_WIDTH, SCREEN_HEIGHT);
    lv_image_set_inner_align(retry_image, LV_IMAGE_ALIGN_STRETCH);
    lv_obj_add_flag(retry_image, LV_OBJ_FLAG_HIDDEN);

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
    lv_obj_set_height(controls[5], 32);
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

    retry_badge = make_label(lyrics_screen, "", &lv_font_montserrat_20, 0xffffff, 0, 0);
    lv_obj_align(retry_badge, LV_ALIGN_BOTTOM_RIGHT, -12, -10);
    lv_obj_set_style_bg_color(retry_badge, lv_color_black(), 0);
    lv_obj_set_style_bg_opa(retry_badge, LV_OPA_80, 0);
    lv_obj_set_style_pad_hor(retry_badge, 6, 0);
    lv_obj_set_style_pad_ver(retry_badge, 3, 0);
    lv_obj_remove_flag(retry_badge, LV_OBJ_FLAG_CLICKABLE);
    lv_obj_add_flag(retry_badge, LV_OBJ_FLAG_HIDDEN);
    if (clock_corner != CLOCK_BOTTOM_LEFT || clock_style != CLOCK_DIGITAL) apply_clock_layout();
}

static void unload_art(void)
{
    if (!current_art.pixels) return;
    lv_image_set_src(cover, NULL);
    lv_obj_add_flag(cover, LV_OBJ_FLAG_HIDDEN);
    lv_image_cache_drop(&cover_source);
    lv_image_header_cache_drop(&cover_source);
    album_art_release(current_art.pixels);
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

static bool uniform_dark_row(const album_art_t *art, unsigned y, uint16_t matte)
{
    const uint16_t *row = (const uint16_t *)(art->pixels + y * art->stride);
    const int red = matte >> 11, green = (matte >> 5) & 63, blue = matte & 31;
    unsigned different = 0;
    for (unsigned sample = 0; sample < 32; ++sample) {
        const uint16_t pixel = row[(2 * sample + 1) * art->width / 64];
        if (abs((pixel >> 11) - red) > 2 || abs(((pixel >> 5) & 63) - green) > 4 ||
            abs((pixel & 31) - blue) > 2) ++different;
    }
    return different <= 2;
}

static void cover_rows(const album_art_t *art, unsigned *first, unsigned *height)
{
    *first = 0;
    *height = art->height;
    if (art->width != SCREEN_WIDTH || art->height < 400) return;
    const uint16_t *last = (const uint16_t *)(art->pixels + (art->height - 1) * art->stride);
    const uint16_t matte = last[art->width / 2];
    if ((matte >> 11) > 5 || ((matte >> 5) & 63) > 10 || (matte & 31) > 6) return;
    unsigned top = 0, bottom = 0;
    while (top < 24 && uniform_dark_row(art, top, matte)) ++top;
    while (bottom < 24 && uniform_dark_row(art, art->height - 1 - bottom, matte)) ++bottom;
    // Require narrow matching bands at both edges so a dark subject is kept intact.
    if (top >= 2 && bottom >= 2 && top < 24 && bottom < 24) {
        *first = top;
        *height = art->height - top - bottom;
    }
}

static bool update_art(void)
{
    bool resized = false;
    lv_display_t *display = lv_display_get_default();
    // Source/geometry changes normally invalidate the whole screen. Schedule
    // bounded bands instead so a cover change cannot monopolize lyric timing.
    lv_display_enable_invalidation(display, false);
    // Keep showing this track's previous image until a replacement is ready.
    if (current_art.pixels && !art_belongs_to_track(&current_art)) {
        unload_art();
        resized = true;
    }
    album_art_t incoming;
    while (xQueueReceive(artwork, &incoming, 0) == pdTRUE) {
        if (!incoming.pixels || !art_matches(&incoming)) {
            album_art_release(incoming.pixels);
            continue;
        }
        unload_art();
        current_art = incoming;
        unsigned first_row, visible_height;
        cover_rows(&incoming, &first_row, &visible_height);
        cover_source = (lv_image_dsc_t) {
            .header = {
                .magic = LV_IMAGE_HEADER_MAGIC,
                .cf = LV_COLOR_FORMAT_RGB565,
                .w = incoming.width,
                .h = visible_height,
                .stride = incoming.stride,
            },
            .data = incoming.pixels + first_row * incoming.stride,
            .data_size = (uint32_t)incoming.stride * visible_height,
        };
        lv_image_set_src(cover, &cover_source);
        ESP_LOGI(TAG, "Displaying cover %ux%u visit=%d", incoming.width, visible_height, incoming.track_visit);
        lv_image_set_pivot(cover, 0, 0);
        lv_obj_set_pos(cover, (SCREEN_WIDTH - incoming.width) / 2,
                       SCREEN_HEIGHT - visible_height);
        lv_obj_remove_flag(cover, LV_OBJ_FLAG_HIDDEN);
        resized = true;
    }
    if (resized) lv_obj_update_layout(lyrics_screen);
    lv_display_enable_invalidation(display, true);
    if (resized) art_repaint_row = 0;
    return resized;
}

static void repaint_art_band(double position)
{
    if (art_repaint_row < 0) return;
    if (normal_scanout && current.speed > 0 && current.cue_end > position &&
            current.cue_end - position < fmin(.65 * current.speed, .5 * (current.cue_end - current.cue_start))) return;
    const lv_area_t band = {0, art_repaint_row, SCREEN_WIDTH - 1,
        LV_MIN(SCREEN_HEIGHT - 1, art_repaint_row + 31)};
    lv_obj_invalidate_area(lyrics_screen, &band);
    art_repaint_row += 32;
    if (art_repaint_row >= SCREEN_HEIGHT) art_repaint_row = -1;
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

static void prepare_upcoming_layout_work(void)
{
    if (current.state != TRACK_ACTIVE) return;
    const double position = current.position + current.speed *
        (esp_timer_get_time() - current.received_us) / 1000000.0;
    if (current.speed > 0 && current.cue_end - position < fmin(.65 * current.speed, .5 * (current.cue_end - current.cue_start))) return;
    char next[TEXT_CAPACITY];
    normalize_display_text(next, sizeof(next), player_next_lyric(&current));
    if (!next[0]) return;
    const bool emoji = current.reverse_emoji && player_emoji_atlas();
    const int spacing = emoji ? FRAME_EMOJI_SIZE + 4 : 9;
    unsigned target = 0;
    while (target < current.future_count && !current.future_text[current.future_offset[target]]) ++target;
    unsigned following = target + 1;
    while (following < current.future_count && !current.future_text[current.future_offset[following]]) ++following;
    const bool preview = target < current.future_count && following < current.future_count &&
        current.future_time[following] - current.future_time[target] <= 12 * (current.speed > 0 ? current.speed : 1);
    const unsigned preferred = ((*current.lyric || *current.previous_lyric) ? 2 : 0) | (preview ? 1 : 0);
    const int preferred_top = preferred & 2 ? PREVIOUS_BOTTOM + PREVIEW_GAP : LYRIC_TOP;
    const int preferred_bottom = preferred & 1 ? PREVIEW_TOP - PREVIEW_GAP : LYRIC_BOTTOM;
    if (!lyric_layout_ready(preferred, next, SCREEN_WIDTH - 48, preferred_bottom - preferred_top,
            640, spacing, emoji ? FRAME_EMOJI_SIZE : 0)) {
        lyric_layout_prepare(preferred, next, SCREEN_WIDTH - 48, preferred_bottom - preferred_top,
            640, spacing, emoji ? FRAME_EMOJI_SIZE : 0);
        return;
    }
    char caption[TEXT_CAPACITY];
    normalize_display_text(caption, sizeof(caption), current.lyric);
    if (!text_shadow_caption_ready(previous_lyric_label, caption)) {
        text_shadow_prepare_caption(previous_lyric_label, caption);
        return;
    }
    if (following < current.future_count) {
        normalize_display_text(caption, sizeof(caption), current.future_text + current.future_offset[following]);
        if (!text_shadow_caption_ready(next_lyric_label, caption)) {
            text_shadow_prepare_caption(next_lyric_label, caption);
            return;
        }
    }
    const lyric_layout_t *upcoming = lyric_layout_prepare(preferred, next, SCREEN_WIDTH - 48,
        preferred_bottom - preferred_top, 640, spacing, emoji ? FRAME_EMOJI_SIZE : 0);
    if (upcoming && !prepare_scaled_future(next, upcoming->scale)) return;
    for (unsigned n = 0; n < 4; ++n) {
        const unsigned slot = (preferred + n) % 4;
        const int top = slot & 2 ? PREVIOUS_BOTTOM + PREVIEW_GAP : LYRIC_TOP;
        const int bottom = slot & 1 ? PREVIEW_TOP - PREVIEW_GAP : LYRIC_BOTTOM;
        if (!lyric_layout_ready(slot, next, SCREEN_WIDTH - 48, bottom - top, 640,
                spacing, emoji ? FRAME_EMOJI_SIZE : 0)) {
            lyric_layout_prepare(slot, next, SCREEN_WIDTH - 48, bottom - top, 640,
                spacing, emoji ? FRAME_EMOJI_SIZE : 0);
            break; // One bounded background preparation per callback.
        }
    }
}

static void prepare_upcoming_layout(void)
{
    const int64_t before = esp_timer_get_time();
    prepare_upcoming_layout_work();
    const double milliseconds = (esp_timer_get_time()-before)/1000.0;
    if (milliseconds > 10 && cue_metrics) {
        const cue_metric_t sample = {.work_kind = 1, .cue = current.cue_start,
            .preparation_ms = milliseconds};
        xQueueSend(cue_metrics, &sample, 0);
    }
}

static void update_metadata_label(lv_obj_t *label, const char *text)
{
    char single_line[TEXT_CAPACITY];
    normalize_display_text(single_line, sizeof(single_line), text);
    for (char *cursor = single_line; *cursor; ++cursor) {
        if (*cursor == '\r' || *cursor == '\n' || *cursor == '\t') *cursor = ' ';
    }
    const char *shown = label == track_label ? plain_title : lv_label_get_text(label);
    if (strcmp(shown, single_line)) {
        if (label == track_label) {
            const lv_font_t *fonts[] = {&lv_font_montserrat_40, &lv_font_montserrat_32, &lv_font_montserrat_24};
            const int width = HEADER_RIGHT - HEADER_LEFT - clock_header_inset();
            const lv_font_t *font = fonts[0];
            lv_point_t measured;
            for (unsigned i = 0; i < sizeof(fonts) / sizeof(fonts[0]); ++i) {
                font = fonts[i];
                lv_text_get_size(&measured, single_line, font, 0, 0, width, LV_TEXT_FLAG_NONE);
                if (measured.y <= TITLE_HEIGHT) break;
            }
            lv_obj_set_style_text_font(label, font, 0);
            lv_obj_set_y(album_label, TITLE_TOP + LV_MIN(measured.y, TITLE_HEIGHT) - 2);
            strcpy(plain_title, single_line);
            if (current.band_title_bytes > 0 && current.band_title_bytes < strlen(text) && !strchr(text, '#')) {
                char band[TEXT_CAPACITY];
                char raw_band[TEXT_CAPACITY];
                memcpy(raw_band, text, current.band_title_bytes);
                raw_band[current.band_title_bytes] = '\0';
                normalize_display_text(band, sizeof(band), raw_band);
                const size_t split = strlen(band);
                lv_label_set_recolor(label, true);
                lv_label_set_text_fmt(label, "#%06" PRIx32 " %.*s#%s",
                                      header_colors[HEADER_BAND], (int)split, single_line, single_line + split);
                text_shadow_prepare(label, plain_title, 0, true);
                return;
            }
            lv_label_set_recolor(label, false);
        }
        lv_label_set_text(label, single_line);
        text_shadow_prepare(label, label == track_label ? plain_title : single_line,
            label == track_label ? 0 : 1, label == track_label);
    }
}

static bool update_next_lyric(double position)
{
    char next[TEXT_CAPACITY];
    normalize_display_text(next, sizeof(next), player_lyric_preview(&current, position));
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

static bool update_previous_lyric(void)
{
    char previous[TEXT_CAPACITY];
    normalize_display_text(previous, sizeof(previous),
                           current.state == TRACK_ACTIVE ? current.previous_lyric : "");
    if (strcmp(previous, rendered_previous)) {
        strcpy(rendered_previous, previous);
        lv_label_set_text(previous_lyric_label, previous);
    }
    const bool was_visible = !lv_obj_has_flag(previous_lyric_label, LV_OBJ_FLAG_HIDDEN);
    if (previous[0]) lv_obj_remove_flag(previous_lyric_label, LV_OBJ_FLAG_HIDDEN);
    else lv_obj_add_flag(previous_lyric_label, LV_OBJ_FLAG_HIDDEN);
    return was_visible != (previous[0] != '\0');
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
    if (!sample || clock_corner == CLOCK_HIDDEN) return;
    const int64_t elapsed = (esp_timer_get_time() - received_us) / 1000000;
    const unsigned seconds = (sample - 1 + elapsed) % 86400;
    if (clock_style == CLOCK_ANALOG) {
        // Wait until the first clock sample so Wi-Fi has already allocated its stack.
        if (!clock_face) create_clock_face();
        if (analog_seconds != seconds) {
            analog_seconds = seconds;
            lv_obj_invalidate(clock_face);
        }
        return;
    }
    const int minute = seconds / 60;
    if (minute == displayed_minute) return;
    displayed_minute = minute;
    const int hour = minute / 60;
    lv_label_set_text_fmt(clock_label, "%d:%02d %s", hour % 12 ? hour % 12 : 12,
                          minute % 60, hour >= 12 ? "PM" : "AM");
    text_shadow_prepare(clock_label, lv_label_get_text(clock_label), 2, false);
}

static void refresh_display_work(lv_timer_t *timer)
{
    harvest_scaled();
    swarm_header_theme_t received;
    if (swarm_header_receive(&received) && !store_header_colors(received.colors, &received)) {
        ESP_LOGW(TAG, "Could not save shared header colors");
    }
    const bool has_new_frame = xQueueReceive(frames, &current, 0) == pdTRUE;
    prepare_song_characters();
    update_retry_display();
    update_local_clock(has_new_frame);
    if (has_new_frame) {
        update_metadata_label(track_label, current.title);
        update_metadata_label(album_label, current.album);
    }
    const int64_t now = esp_timer_get_time();
    const double elapsed = (now - current.received_us) / 1000000.0;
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
    const double previous_cue_start = current.cue_start;
    const double position = player_advance_lyrics(&current, elapsed);
    const bool preview_resized = update_next_lyric(position);
    // A full artwork repaint must not occupy the next lyric boundary.
    const bool initial_art = !current_art.pixels || current_art.track_visit != current.track_visit;
    const bool safe_art_window = current.speed <= 0 || !*current.lyric ||
        (position - current.cue_start > .10 * current.speed &&
         current.cue_end - position > .50 * current.speed);
    if (initial_art || safe_art_window) update_art();
    repaint_art_band(position);
    const bool previous_resized = (has_new_frame || current.cue_start != previous_cue_start)
        && update_previous_lyric();
    const bool resized = preview_resized || previous_resized;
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
    pending_display_visit = current.state == TRACK_ACTIVE ? current.track_visit : 0;
    pending_full_speed = pending_display_visit && song_characters_ready && art_repaint_row < 0 &&
        (current.art_count <= 0 || (current_art.pixels && current_art.track_visit == current.track_visit));
    if (!resized && !content_changed && rendered_edge == (size_t)(progress * sweep_width)) {
        prepare_upcoming_layout();
        return;
    }

    if (content_changed || resized) {
        const int64_t prepare_started = esp_timer_get_time();
        const unsigned builds_before = synchronous_builds;
        strcpy(rendered_line, line);
        rendered_as_lyric = lyric;
        rendered_with_emoji = atlas != NULL;
        const int left = 24;
        const int bottom = lv_obj_has_flag(next_lyric_label, LV_OBJ_FLAG_HIDDEN)
            ? LYRIC_BOTTOM : PREVIEW_TOP - PREVIEW_GAP;
        const int top = lv_obj_has_flag(previous_lyric_label, LV_OBJ_FLAG_HIDDEN)
            ? LYRIC_TOP : PREVIOUS_BOTTOM + PREVIEW_GAP;
        const lv_font_t *font = &lv_font_montserrat_48;
        const int spacing = atlas ? FRAME_EMOJI_SIZE + 4 : 9;
        const unsigned slot = (top != LYRIC_TOP ? 2 : 0) | (bottom != LYRIC_BOTTOM ? 1 : 0);
        const bool prelayout = lyric_layout_ready(slot, line, SCREEN_WIDTH - 48, bottom - top,
            lyric ? 640 : 256, spacing, atlas ? FRAME_EMOJI_SIZE : 0);
        const lyric_layout_t *layout = lyric_layout_prepare(slot, line, SCREEN_WIDTH - 48,
            bottom - top, lyric ? 640 : 256, spacing, atlas ? FRAME_EMOJI_SIZE : 0);
        if (!layout) return;
        lv_obj_set_style_text_line_space(line_group, spacing, 0);
        // Geometry and raster masks are already prepared; do not run LVGL text layout again.
        rendered_scale = layout->scale;
        lv_obj_set_size(line_group, layout->width * rendered_scale / 256,
            layout->height * rendered_scale / 256);
        // Scale individual glyph images, avoiding a full-line ARGB transform layer.
        lv_obj_set_style_transform_scale_x(line_group, 256, 0);
        lv_obj_set_style_transform_scale_y(line_group, 256, 0);
        lv_obj_set_x(line_group, left);
        const int line_y = top - LYRIC_TOP + (bottom - top - layout->height * layout->scale / 256) / 2;
        lv_obj_set_y(line_group, line_y);
        glyph_count = layout->count;
        memcpy(glyphs, layout->glyphs, glyph_count * sizeof(*glyphs));
        layout_emoji(atlas, font);
        for (unsigned i = 0; i < glyph_count; ++i) {
            const unsigned end = glyphs[i].start + glyphs[i].advance;
            glyphs[i].pos.x = glyphs[i].pos.x * rendered_scale / 256;
            glyphs[i].pos.y = glyphs[i].pos.y * rendered_scale / 256;
            glyphs[i].start = glyphs[i].start * rendered_scale / 256;
            glyphs[i].advance = end * rendered_scale / 256 - glyphs[i].start;
        }
        for (unsigned i = 0; i < emoji_run_count; ++i) {
            emoji_runs[i].pos.x = emoji_runs[i].pos.x * rendered_scale / 256;
            emoji_runs[i].pos.y = emoji_runs[i].pos.y * rendered_scale / 256;
        }
        sweep_width = layout->sweep * rendered_scale / 256;
        prepare_line_glyphs();
        if (lyric && !lyric_bitmap_ready) {
            // Preserve correct sizing if an unusually large character set fills
            // the glyph cache. The normal cached path never needs this layer.
            memcpy(glyphs, layout->glyphs, glyph_count * sizeof(*glyphs));
            rendered_scale = 256;
            sweep_width = layout->sweep;
            layout_emoji(atlas, font);
            prepare_line_glyphs();
            lv_obj_set_size(line_group, layout->width, layout->height);
            lv_obj_set_style_transform_scale_x(line_group, layout->scale, 0);
            lv_obj_set_style_transform_scale_y(line_group, layout->scale, 0);
        }
        const cue_metric_t metric = {.visit = current.track_visit, .cue = current.cue_start,
            .position = position - current.speed * current.lyric_advance_seconds, .timestamp = now,
            .advance_ms = current.lyric_advance_seconds * 1000., .speed = current.speed,
            .preparation_ms = (esp_timer_get_time()-prepare_started)/1000.0,
            .changed = content_changed && lyric, .cached = lyric_bitmap_ready && prepared_native_size, .prelayout = prelayout,
            .scale = rendered_scale, .future_scale = scaled_future_scale, .sync_builds = synchronous_builds - builds_before,
            .jobs = pending_count, .cache_bytes = scaled_bytes};
        if (metric.changed) { pending_cue = metric; pending_cue_ready = true; }
        if (cue_metrics) xQueueSend(cue_metrics, &metric, 0);
    }
    // The expensive cue setup above can consume part of the lyric's duration.
    // Sample the playback clock after that work so the first rendered edge is current.
    const int64_t ready_at = esp_timer_get_time();
    const double ready_position = position + current.speed * (ready_at - now) / 1000000.0;
    const double highlight = highlight_position(ready_position, ready_at);
    progress = !lyric ? 0 : current.cue_end > current.cue_start ?
        (highlight - current.cue_start) / (current.cue_end - current.cue_start) : 1;
    progress = fmax(0.0, fmin(1.0, progress));
    const unsigned before = rendered_edge;
    rendered_edge = (size_t)(progress * sweep_width);
    if (content_changed || resized || !lyric_bitmap_ready) lv_obj_invalidate(line_group);
    else invalidate_highlight_strip(before, rendered_edge);
    if (!content_changed && !resized) prepare_upcoming_layout();
}

static void refresh_display(lv_timer_t *timer)
{
    const int64_t before = esp_timer_get_time();
    refresh_display_work(timer);
    const double milliseconds = (esp_timer_get_time()-before)/1000.0;
    if (milliseconds > 30 && cue_metrics) {
        const cue_metric_t sample = {.work_kind = 2, .cue = current.cue_start,
            .preparation_ms = milliseconds};
        xQueueSend(cue_metrics, &sample, 0);
    }
}

static void profile_render(lv_event_t *event)
{
    static int64_t before;
    if (lv_event_get_code(event) == LV_EVENT_RENDER_START) before = esp_timer_get_time();
    else if (lv_event_get_code(event) == LV_EVENT_RENDER_READY && before) {
        const double milliseconds = (esp_timer_get_time()-before)/1000.0;
        if (milliseconds > 40 && cue_metrics) {
            const cue_metric_t sample = {.work_kind = 3, .cue = current.cue_start,
                .preparation_ms = milliseconds};
            xQueueSend(cue_metrics, &sample, 0);
        }
    }
}

void app_main(void)
{
    display_board_boot_log();
    ESP_ERROR_CHECK(nvs_flash_init());
    load_settings();
    glyphs = heap_caps_calloc(TEXT_CAPACITY, sizeof(*glyphs), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    frames = xQueueCreateWithCaps(1, sizeof(player_frame_t), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    artwork = xQueueCreate(2, sizeof(album_art_t));
    cue_metrics = xQueueCreateWithCaps(16, sizeof(cue_metric_t), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (cue_metrics) xTaskCreatePinnedToCoreWithCaps(log_cue_metrics, "cue_metrics", 4096,
        NULL, 1, NULL, 0, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (!glyphs || !frames || !artwork) {
        ESP_LOGE(TAG, "Could not allocate display queues");
        return;
    }

    ESP_ERROR_CHECK(display_board_start(upside_down));
    ESP_ERROR_CHECK(album_art_buffers_init() ? ESP_OK : ESP_ERR_NO_MEM);
    lv_display_add_event_cb(lv_display_get_default(), acknowledge_presented_frame, LV_EVENT_REFR_READY, NULL);
    lv_display_add_event_cb(lv_display_get_default(), profile_render, LV_EVENT_RENDER_START, NULL);
    lv_display_add_event_cb(lv_display_get_default(), profile_render, LV_EVENT_RENDER_READY, NULL);
    current.state = *settings.ssid ? CONNECTING_WIFI : NEED_WIFI;
    ESP_ERROR_CHECK(esp_lv_adapter_lock(-1));
    create_lyrics_screen();
    ESP_ERROR_CHECK(lyric_layout_init(lyrics_screen) ? ESP_OK : ESP_ERR_NO_MEM);
    if (!text_shadow_init(lyrics_screen, text_outline, sizeof(text_outline)/sizeof(text_outline[0]))) {
        ESP_LOGW(TAG, "Shadow cache unavailable; using uncached outlines");
    } else {
        const char *clock_characters = "0123456789:APM";
        for (const char *p = clock_characters; *p; ++p)
            text_shadow_prepare_character(&lv_font_montserrat_24, (uint8_t)*p);
    }
    lv_screen_load(lyrics_screen);
    if (current.state == NEED_WIFI) open_settings(NULL);
    refresh_display(NULL);
    lv_timer_create(refresh_display, 5, NULL);
    esp_lv_adapter_unlock();
    ESP_ERROR_CHECK(display_board_enable_backlight());

    if (*settings.ssid && player_network_start(settings.ssid, settings.password, settings.address,
                                               frames, artwork) != ESP_OK) {
        ESP_LOGE(TAG, "Could not start display network worker");
        ESP_ERROR_CHECK(esp_lv_adapter_lock(-1));
        current.state = NEED_WIFI;
        esp_lv_adapter_unlock();
    }
    swarm_header_seen(&last_shared_header);
    display_capture_start();
    display_board_start_recovery();
}
