#include "network.h"
#include "player.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>

#include "esp_check.h"
#include "esp_event.h"
#include "esp_heap_caps.h"
#include "esp_http_client.h"
#include "esp_netif.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "freertos/event_groups.h"
#include "freertos/task.h"

static const char *TAG = "paf_network";
static EventGroupHandle_t wifi_events;
static QueueHandle_t frame_queue;
static QueueHandle_t art_queue;
static const char *player_host;

enum {
    HAVE_IP = BIT0,
    STATUS_LIMIT = 256 * 1024,
    ART_LIMIT = 1024 * 1024,
    POLL_MS = 300,
};

typedef struct {
    uint8_t *data;
    size_t size;
    size_t capacity;
    size_t limit;
    double server_time;
    bool failed;
} response_t;

static esp_err_t receive_http(esp_http_client_event_t *event)
{
    response_t *response = event->user_data;
    if (event->event_id == HTTP_EVENT_ON_HEADER && event->header_key &&
            strcasecmp(event->header_key, "X-PAF-Server-Time") == 0) {
        response->server_time = strtod(event->header_value, NULL);
    }
    if (event->event_id != HTTP_EVENT_ON_DATA || event->data_len <= 0) return ESP_OK;
    const size_t incoming = (size_t)event->data_len;
    if (response->failed || incoming > response->limit - response->size) {
        response->failed = true;
        return ESP_FAIL;
    }
    const size_t required = response->size + incoming + 1;
    if (required > response->capacity) {
        size_t capacity = response->capacity ? response->capacity : 8192;
        while (capacity < required) capacity *= 2;
        if (capacity > response->limit + 1) capacity = response->limit + 1;
        uint8_t *data = heap_caps_realloc(response->data, capacity, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
        if (!data) {
            response->failed = true;
            return ESP_ERR_NO_MEM;
        }
        response->data = data;
        response->capacity = capacity;
    }
    memcpy(response->data + response->size, event->data, incoming);
    response->size += incoming;
    response->data[response->size] = '\0';
    return ESP_OK;
}

static bool get_response(const char *path, response_t *response)
{
    char url[128];
    snprintf(url, sizeof(url), "http://%s:666%s", player_host, path);
    const esp_http_client_config_t config = {
        .url = url,
        .event_handler = receive_http,
        .user_data = response,
        .timeout_ms = 1300,
        .disable_auto_redirect = true,
        .buffer_size = 4096,
    };
    esp_http_client_handle_t client = esp_http_client_init(&config);
    if (!client) return false;
    esp_http_client_set_header(client, "Cache-Control", "no-cache");
    const bool ok = esp_http_client_perform(client) == ESP_OK && !response->failed
        && response->size && esp_http_client_get_status_code(client) == 200
        && esp_http_client_is_complete_data_received(client);
    esp_http_client_cleanup(client);
    return ok;
}

static bool poll_player(player_frame_t *frame)
{
    response_t response = {.limit = STATUS_LIMIT};
    const int64_t before = esp_timer_get_time();
    const bool received = get_response("/api/status", &response);
    const int64_t after = esp_timer_get_time();
    const bool valid = received && player_parse_status((const char *)response.data,
        (after - before) / 2000000.0, response.server_time, frame);
    if (valid) frame->received_us = after;
    free(response.data);
    return valid;
}

static void publish_art(album_art_t *art)
{
    if (xQueueSend(art_queue, art, 0) == pdTRUE) return;
    album_art_t discarded;
    if (xQueueReceive(art_queue, &discarded, 0) == pdTRUE) free(discarded.pixels);
    if (xQueueSend(art_queue, art, 0) != pdTRUE) free(art->pixels);
}

static void read_art(const player_frame_t *frame)
{
    album_art_t art = {.generation = frame->art_generation, .track_visit = frame->track_visit};
    response_t response = {.limit = ART_LIMIT};
    if (get_response("/api/art", &response)) {
        album_art_decode(response.data, response.size, &art);
    }
    free(response.data);

    // Artwork can change while the HTTP request or decode is in progress.
    player_frame_t check;
    if (poll_player(&check)) {
        xQueueOverwrite(frame_queue, &check);
        if (check.state == TRACK_ACTIVE && check.art_generation == art.generation
                && check.track_visit == art.track_visit) {
            publish_art(&art);
            return;
        }
    }
    free(art.pixels);
}

static void on_wifi_event(void *context, esp_event_base_t base, int32_t id, void *event)
{
    if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        xEventGroupSetBits(wifi_events, HAVE_IP);
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        xEventGroupClearBits(wifi_events, HAVE_IP);
    }
}

static void player_worker(void *context)
{
    player_frame_t frame;
    int64_t last_connect = -5000000;
    int generation = -1;
    int track_visit = -1;
    unsigned misses = 1;
    bool had_wifi = false;
    for (;;) {
        const bool online = (xEventGroupGetBits(wifi_events) & HAVE_IP) != 0;
        if (!online) {
            if (had_wifi) {
                had_wifi = false;
                last_connect = -5000000;
            }
            const int64_t now = esp_timer_get_time();
            if (now - last_connect >= 5000000) {
                last_connect = now;
                esp_wifi_connect();
            }
            frame = (player_frame_t){.state = CONNECTING_WIFI};
            xQueueOverwrite(frame_queue, &frame);
            generation = track_visit = -1;
            misses = 1;
            vTaskDelay(pdMS_TO_TICKS(500));
            continue;
        }
        had_wifi = true;
        if (!poll_player(&frame)) {
            if (++misses >= 2) {
                frame = (player_frame_t){.state = WAITING_FOR_PLAYER};
                xQueueOverwrite(frame_queue, &frame);
                generation = track_visit = -1;
            }
            vTaskDelay(pdMS_TO_TICKS(650));
            continue;
        }
        misses = 0;
        xQueueOverwrite(frame_queue, &frame);
        if (frame.state == TRACK_ACTIVE && frame.art_count > 0) {
            if (generation != frame.art_generation || track_visit != frame.track_visit) {
                generation = frame.art_generation;
                track_visit = frame.track_visit;
                read_art(&frame);
            }
        } else {
            generation = track_visit = -1;
        }
        vTaskDelay(pdMS_TO_TICKS(POLL_MS));
    }
}

esp_err_t player_network_start(const char *ssid, const char *password, const char *host,
                               QueueHandle_t frames, QueueHandle_t artwork)
{
    frame_queue = frames;
    art_queue = artwork;
    player_host = host;

    wifi_events = xEventGroupCreate();
    ESP_RETURN_ON_FALSE(wifi_events, ESP_ERR_NO_MEM, TAG, "Wi-Fi status group");
    ESP_RETURN_ON_ERROR(esp_netif_init(), TAG, "TCP/IP");
    ESP_RETURN_ON_ERROR(esp_event_loop_create_default(), TAG, "network events");
    ESP_RETURN_ON_FALSE(esp_netif_create_default_wifi_sta(), ESP_FAIL, TAG, "Wi-Fi station");
    wifi_init_config_t init = WIFI_INIT_CONFIG_DEFAULT();
    ESP_RETURN_ON_ERROR(esp_wifi_init(&init), TAG, "Wi-Fi initialize");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(IP_EVENT, IP_EVENT_STA_GOT_IP, on_wifi_event, NULL),
                        TAG, "Wi-Fi address event");
    ESP_RETURN_ON_ERROR(esp_event_handler_register(WIFI_EVENT, WIFI_EVENT_STA_DISCONNECTED, on_wifi_event, NULL),
                        TAG, "Wi-Fi disconnect event");
    ESP_RETURN_ON_ERROR(esp_wifi_set_storage(WIFI_STORAGE_RAM), TAG, "Wi-Fi credential storage");
    ESP_RETURN_ON_ERROR(esp_wifi_set_mode(WIFI_MODE_STA), TAG, "Wi-Fi station mode");
    wifi_config_t network = {0};
    memcpy(network.sta.ssid, ssid, strlen(ssid));
    memcpy(network.sta.password, password, strlen(password));
    network.sta.threshold.authmode = *password ? WIFI_AUTH_WPA2_PSK : WIFI_AUTH_OPEN;
    network.sta.pmf_cfg.capable = true;
    ESP_RETURN_ON_ERROR(esp_wifi_set_config(WIFI_IF_STA, &network), TAG, "Wi-Fi settings");
    ESP_RETURN_ON_ERROR(esp_wifi_start(), TAG, "Wi-Fi start");
    return xTaskCreatePinnedToCore(player_worker, "paf_wifi", 10 * 1024, NULL, 3, NULL, 0) == pdPASS
        ? ESP_OK : ESP_ERR_NO_MEM;
}
