#include "network.h"
#include "board.h"
#include "player.h"
#include "player_clock.h"
#include "swarm.h"

#include <stdio.h>
#include <limits.h>
#include <stdlib.h>
#include <string.h>
#include <strings.h>
#include <stdatomic.h>

#include "esp_check.h"
#include "esp_log.h"
#include "esp_event.h"
#include "esp_heap_caps.h"
#include "esp_http_client.h"
#include "esp_netif.h"
#include "esp_timer.h"
#include "esp_wifi.h"
#include "lwip/sockets.h"
#include "freertos/event_groups.h"
#include "freertos/idf_additions.h"
#include "freertos/task.h"

static const char *TAG = "paf_network";
static EventGroupHandle_t wifi_events;
static QueueHandle_t frame_queue;
static QueueHandle_t art_queue;
static const char *player_host;
static const char *configured_host;
static char discovered_host[16];
static uint32_t upstream_peer;
static uint32_t ignored_peer;
static unsigned upstream_failures;
static int64_t ignored_until_us;
static QueueHandle_t action_queue;
static _Atomic uint32_t control_address;
static _Atomic(uint8_t *) emoji_atlas;

const uint8_t *player_emoji_atlas(void)
{
    return atomic_load(&emoji_atlas);
}
typedef struct {
    uint32_t address;
    char action[24];
    int64_t expires;
} control_request_t;

bool player_send_action(const char *action)
{
    control_request_t request = {.address = atomic_load(&control_address),
                                 .expires = esp_timer_get_time() + 2000000};
    if (!request.address || !action_queue) return false;
    snprintf(request.action, sizeof(request.action), "%s", action);
    return xQueueSend(action_queue, &request, 0) == pdTRUE;
}

bool player_request_firmware_update(void)
{
    if (!action_queue || !configured_host) return false;
    control_request_t request = {.address = inet_addr(configured_host),
                                 .expires = esp_timer_get_time() + 15000000};
    if (!request.address) return false;
    snprintf(request.action, sizeof(request.action), "firmware-update");
    return xQueueSend(action_queue, &request, 0) == pdTRUE;
}

static void control_worker(void *unused)
{
    control_request_t request;
    while (xQueueReceive(action_queue, &request, portMAX_DELAY) == pdTRUE) {
        const bool update = strcmp(request.action, "firmware-update") == 0;
        if (esp_timer_get_time() > request.expires ||
                (!update && request.address != atomic_load(&control_address))) continue;
        char host[16], url[80], body[64];
        const uint32_t target = update ? inet_addr(configured_host) : request.address;
        if (!target) continue;
        inet_ntop(AF_INET, &target, host, sizeof(host));
        snprintf(url, sizeof(url), update ? "http://%s:666/api/waveshare-update-request" : "http://%s:666/api/action", host);
        if (update) snprintf(body, sizeof(body), "{}");
        else snprintf(body, sizeof(body), "{\"action\":\"%s\"}", request.action);
        esp_http_client_config_t config = {.url=url, .method=HTTP_METHOD_POST, .timeout_ms=8000};
        esp_http_client_handle_t client = esp_http_client_init(&config);
        if (!client) continue;
        esp_http_client_set_header(client, "Content-Type", "application/json");
        esp_http_client_set_post_field(client, body, strlen(body));
        esp_err_t result = esp_http_client_perform(client);
        ESP_LOGI(TAG, "Control %s: %s HTTP %d", request.action, esp_err_to_name(result),
                 esp_http_client_get_status_code(client));
        esp_http_client_cleanup(client);
    }
}
static char last_failure[128];

enum {
    HAVE_IP = BIT0,
    STATUS_LIMIT = 256 * 1024,
    ART_LIMIT = 1024 * 1024,
    PREFETCH_LIMIT = 128 * 1024,
    POLL_MS = 300,
    PLAYER_STACK_SIZE = 18 * 1024,
};

typedef struct {
    uint8_t *data;
    size_t size;
    size_t capacity;
    size_t limit;
    double server_time;
    unsigned local_clock_plus_one;
    bool failed;
} response_t;

static esp_err_t receive_http(esp_http_client_event_t *event)
{
    response_t *response = event->user_data;
    if (event->event_id == HTTP_EVENT_ON_HEADER && event->header_key &&
            strcasecmp(event->header_key, "X-PAF-Server-Time") == 0) {
        response->server_time = strtod(event->header_value, NULL);
    }
    if (event->event_id == HTTP_EVENT_ON_HEADER && event->header_key && event->header_value
            && strcasecmp(event->header_key, "X-PAF-Local-Seconds") == 0) {
        char *end;
        const long second = strtol(event->header_value, &end, 10);
        if (end != event->header_value && !*end && second >= 0 && second < 86400) {
            response->local_clock_plus_one = (unsigned)second + 1;
        }
    }
    if (event->event_id == HTTP_EVENT_ON_HEADER && event->header_key && event->header_value &&
            strcasecmp(event->header_key, "Content-Length") == 0 && !response->data) {
        char *end;
        const unsigned long length = strtoul(event->header_value, &end, 10);
        if (end != event->header_value && !*end && length && length <= response->limit) {
            response->data = heap_caps_malloc(length + 1, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
            if (response->data) response->capacity = length + 1;
        }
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
    const uint32_t peer = upstream_peer;
    if (peer) {
        char address[INET_ADDRSTRLEN];
        if (!inet_ntop(AF_INET, &peer, address, sizeof(address))) return false;
        snprintf(url, sizeof(url), "http://%s:36661%s", address, path);
    } else {
        snprintf(url, sizeof(url), "http://%s:666%s", player_host, path);
    }
    const esp_http_client_config_t config = {
        .url = url,
        .event_handler = receive_http,
        .user_data = response,
        .timeout_ms = peer ? 1800 : response->limit == ART_LIMIT ? 8000 : response->limit == PREFETCH_LIMIT ? 1000 : 4500,
        .disable_auto_redirect = true,
        .buffer_size = 1024,
    };
    esp_http_client_handle_t client = esp_http_client_init(&config);
    if (!client) return false;
    esp_http_client_set_header(client, "Cache-Control", "no-cache");
    const esp_err_t result = esp_http_client_perform(client);
    const int code = esp_http_client_get_status_code(client);
    const bool ok = result == ESP_OK && !response->failed
        && response->size && esp_http_client_get_status_code(client) == 200
        && esp_http_client_is_complete_data_received(client);
    if (!ok) snprintf(last_failure, sizeof(last_failure), "%s, HTTP %d, %u bytes",
        esp_err_to_name(result), code, (unsigned)response->size);
    if (!ok) ESP_LOGW(TAG, "GET %s result=%s HTTP=%d bytes=%u oversized_or_memory=%d complete=%d",
        url, esp_err_to_name(result), code, (unsigned)response->size, response->failed,
        esp_http_client_is_complete_data_received(client));
    esp_http_client_cleanup(client);
    return ok;
}

static bool poll_player(player_frame_t *frame)
{
    static player_clock_t clock;
    const int previous_generation = frame->art_generation;
    const int previous_visit = frame->track_visit;
    response_t response = {.limit = STATUS_LIMIT};
    const int64_t before = esp_timer_get_time();
    const bool received = get_response("/api/status", &response);
    const int64_t after = esp_timer_get_time();
    const bool valid = received && player_parse_status((const char *)response.data,
        (after - before) / 2000000.0, response.server_time, frame);
    if (valid) {
        frame->received_us = after;
        player_clock_update(&clock, frame);
        frame->local_clock_plus_one = response.local_clock_plus_one;
        if (!upstream_peer) {
            if (frame->state != TRACK_ACTIVE || frame->art_generation != previous_generation ||
                frame->track_visit != previous_visit) swarm_clear_art();
            swarm_publish_owned("/api/status", &response.data, response.size, response.server_time,
                          response.local_clock_plus_one);
        }
    }
    if (received && !valid) ESP_LOGW(TAG, "Status JSON invalid, bytes=%u", (unsigned)response.size);
    if (received && !valid) snprintf(last_failure, sizeof(last_failure), "Invalid player status JSON");
    free(response.data);
    return valid;
}

static bool discover_player(player_frame_t *frame)
{
    static const char query[] = "PAFPlayer display discover v1";
    static const char reply[] = "PAFPlayer display here v1";
    int fd = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
    if (fd < 0) return false;
    int enabled = 1;
    struct timeval timeout = {.tv_sec = 1};
    struct sockaddr_in peer = {.sin_family = AF_INET, .sin_port = htons(666),
                               .sin_addr.s_addr = INADDR_BROADCAST};
    socklen_t size = sizeof(peer);
    char message[64];
    int received = -1;
    if (setsockopt(fd, SOL_SOCKET, SO_BROADCAST, &enabled, sizeof(enabled)) == 0 &&
            setsockopt(fd, SOL_SOCKET, SO_RCVTIMEO, &timeout, sizeof(timeout)) == 0 &&
            sendto(fd, query, sizeof(query)-1, 0, (struct sockaddr *)&peer, size) >= 0)
        received = recvfrom(fd, message, sizeof(message), 0, (struct sockaddr *)&peer, &size);
    close(fd);
    if (received != sizeof(reply)-1 || peer.sin_port != htons(666) ||
            memcmp(message, reply, sizeof(reply)-1) != 0 ||
            !inet_ntop(AF_INET, &peer.sin_addr, discovered_host, sizeof(discovered_host))) return false;
    player_host = discovered_host;
    if (poll_player(frame)) {
        ESP_LOGI(TAG, "Verified discovered player %s:666", player_host);
        return true;
    }
    player_host = configured_host;
    return false;
}

static void publish_art(album_art_t *art)
{
    if (xQueueSend(art_queue, art, 0) == pdTRUE) return;
    album_art_t discarded;
    if (xQueueReceive(art_queue, &discarded, 0) == pdTRUE) album_art_release(discarded.pixels);
    if (xQueueSend(art_queue, art, 0) != pdTRUE) album_art_release(art->pixels);
}

static void prefetch_next_cover(album_art_t *cached, uint32_t *cached_key)
{
    response_t response = {.limit = PREFETCH_LIMIT};
    if (get_response("/api/waveshare/next-art", &response) && response.size > 4) {
        const uint8_t *bytes = response.data;
        const uint32_t key = (uint32_t)bytes[0] | ((uint32_t)bytes[1] << 8)
            | ((uint32_t)bytes[2] << 16) | ((uint32_t)bytes[3] << 24);
        if (key && key != *cached_key) {
            album_art_release(cached->pixels);
            *cached = (album_art_t){.prefetched = true};
            *cached_key = 0;
            if (album_art_decode(bytes + 4, response.size - 4, cached)) *cached_key = key;
        }
        if (!upstream_peer) swarm_publish_owned("/api/waveshare/next-art", &response.data, response.size, 0, 0);
    }
    free(response.data);
}

static bool read_art(player_frame_t *frame, unsigned rotation, bool *canvas_available)
{
    album_art_t art = {.generation = frame->art_generation, .track_visit = frame->track_visit};
    response_t response = {.limit = ART_LIMIT};
    char path[72];
    snprintf(path, sizeof(path), "/api/art?display=waveshare7b-canvas&index=%u", rotation);
    if (get_response(path, &response)) {
        album_art_decode(response.data, response.size, &art);
    }
    *canvas_available = art.pixels != NULL;
    if (!art.pixels) {
        free(response.data);
        response = (response_t){.limit = ART_LIMIT};
        if (get_response("/api/art", &response))
            album_art_decode(response.data, response.size, &art);
    }
    if (!art.pixels) {
        free(response.data);
        response = (response_t){.limit = ART_LIMIT};
        if (get_response("/api/art?display=waveshare7b", &response))
            album_art_decode(response.data, response.size, &art);
    }
    if (!art.pixels) {
        ESP_LOGW(TAG, "Cover unavailable (%u bytes), will retry", (unsigned)response.size);
        free(response.data);
        return false;
    }

    // Reuse the published status buffer to check whether playback changed during
    // the artwork download. The queue holds its own copy of the earlier status.
    if (poll_player(frame) && frame->state == TRACK_ACTIVE
            && frame->art_generation == art.generation && frame->track_visit == art.track_visit) {
        if (!upstream_peer) swarm_publish_owned("/api/art", &response.data, response.size, 0, 0);
        free(response.data);
        publish_art(&art);
        return true;
    }
    free(response.data);
    album_art_release(art.pixels);
    return false;
}

static void on_wifi_event(void *context, esp_event_base_t base, int32_t id, void *event)
{
    if (base == IP_EVENT && id == IP_EVENT_STA_GOT_IP) {
        ip_event_got_ip_t *ip = event;
        ESP_LOGI(TAG, "Wi-Fi connected IP=" IPSTR " gateway=" IPSTR " player=%s:666",
            IP2STR(&ip->ip_info.ip), IP2STR(&ip->ip_info.gw), player_host);
        xEventGroupSetBits(wifi_events, HAVE_IP);
        swarm_online(true);
        swarm_confirm_boot();
    } else if (base == WIFI_EVENT && id == WIFI_EVENT_STA_DISCONNECTED) {
        wifi_event_sta_disconnected_t *disconnected = event;
        ESP_LOGW(TAG, "Wi-Fi disconnected reason=%u", disconnected->reason);
        xEventGroupClearBits(wifi_events, HAVE_IP);
        swarm_online(false);
    }
}

static void player_worker(void *context)
{
    ESP_LOGI(TAG, "Playback network worker started");
    player_frame_t *frame = context;
    int64_t last_connect = -5000000;
    int generation = -1;
    int track_visit = -1;
    unsigned rotation = 0;
    bool canvas_available = false;
    int64_t next_art_rotation = 0;
    int64_t next_emoji_attempt = 0;
    int64_t retry_art_us = 0;
    unsigned misses = 0;
    int64_t next_discovery = 0;
    bool had_wifi = false;
    album_art_t cached = {0};
    uint32_t cached_key = 0;
    int64_t next_prefetch = 0;
    for (;;) {
        const bool online = (xEventGroupGetBits(wifi_events) & HAVE_IP) != 0;
        if (!online) {
            atomic_store(&control_address, 0);
            if (had_wifi) {
                had_wifi = false;
                last_connect = -5000000;
            }
            const int64_t now = esp_timer_get_time();
            if (now - last_connect >= 5000000) {
                last_connect = now;
                if (misses < UINT_MAX) ++misses;
                esp_wifi_connect();
            }
            memset(frame, 0, sizeof(*frame));
            frame->state = CONNECTING_WIFI;
            frame->retry_count = misses;
            xQueueOverwrite(frame_queue, frame);
            generation = track_visit = -1;
            album_art_release(cached.pixels);
            cached = (album_art_t){0};
            cached_key = 0;
            next_prefetch = 0;
            player_host = configured_host;
            next_discovery = 0;
            vTaskDelay(pdMS_TO_TICKS(500));
            continue;
        }
        had_wifi = true;
        const uint32_t announced_leader = swarm_remote_leader();
        if (ignored_peer && (announced_leader != ignored_peer || esp_timer_get_time() >= ignored_until_us)) {
            ignored_peer = 0;
            upstream_failures = 0;
        }
        const uint32_t leader = announced_leader == ignored_peer ? 0 : announced_leader;
        if (leader != upstream_peer) {
            upstream_peer = leader;
            generation = track_visit = -1;
            retry_art_us = 0;
            next_prefetch = 0;
        }
        swarm_apply_requested_update();
        bool ready = poll_player(frame);
        if (upstream_peer) {
            if (ready) upstream_failures = 0;
            else if (++upstream_failures >= 4) {
                ignored_peer = upstream_peer;
                ignored_until_us = esp_timer_get_time() + 30000000;
                upstream_peer = 0;
                upstream_failures = 0;
                player_host = configured_host;
                next_discovery = 0;
                ESP_LOGW(TAG, "Swarm leader stopped answering; trying configured PAFPlayer %s:666", player_host);
            }
        }
        if (!ready && !upstream_peer && esp_timer_get_time() >= next_discovery) {
            player_host = configured_host;
            ready = discover_player(frame);
            next_discovery = esp_timer_get_time() + 10000000;
        }
        if (!ready) {
            atomic_store(&control_address, 0);
            if (misses < UINT_MAX) ++misses;
            if (misses >= 2 || frame->state != TRACK_ACTIVE) {
                memset(frame, 0, sizeof(*frame));
                frame->state = WAITING_FOR_PLAYER;
                frame->retry_count = misses;
                snprintf(frame->title, sizeof(frame->title), "Wi-Fi connected | Server %s:666", player_host);
                snprintf(frame->album, sizeof(frame->album), "%s | Retrying automatically. Check PC address and firewall.", last_failure);
                xQueueOverwrite(frame_queue, frame);
                generation = track_visit = -1;
            } else {
                frame->retry_count = misses;
                xQueueOverwrite(frame_queue, frame);
            }
            if (misses >= 100) {
                char reason[150];
                snprintf(reason, sizeof(reason), "Waiting for PAFPlayer failed %u consecutive tries; server %s:666", misses, player_host);
                display_board_reboot(reason);
            }
            vTaskDelay(pdMS_TO_TICKS(650));
            continue;
        }
        misses = 0;
        atomic_store(&control_address, inet_addr(player_host));
        xQueueOverwrite(frame_queue, frame);
        if (cached.pixels && frame->state == TRACK_ACTIVE && frame->art_key == cached_key) {
            cached.track_visit = frame->track_visit;
            publish_art(&cached);
            cached = (album_art_t){0};
            cached_key = 0;
            next_prefetch = esp_timer_get_time() + 3000000;
        } else if (cached.pixels && frame->movie) {
            album_art_release(cached.pixels);
            cached = (album_art_t){0};
            cached_key = 0;
        }
        // Finish cold text/glyph rendering before concurrent JPEG decode and
        // PSRAM image copies compete with RGB bounce-buffer refills.
        if (frame->state == TRACK_ACTIVE && !player_display_is_presented(frame->track_visit)) {
            vTaskDelay(pdMS_TO_TICKS(POLL_MS));
            continue;
        }
        if (frame->reverse_emoji && !player_emoji_atlas() && esp_timer_get_time() >= next_emoji_attempt) {
            enum { ATLAS_BYTES = FRAME_EMOJI_SIZE * FRAME_EMOJI_SIZE * 4 * FRAME_EMOJI_COUNT };
            response_t atlas = {.limit = ATLAS_BYTES};
            if (get_response("/api/waveshare-emoji", &atlas) && atlas.size == ATLAS_BYTES) {
                if (!upstream_peer) swarm_publish("/api/waveshare-emoji", atlas.data, atlas.size, 0, 0);
                atomic_store(&emoji_atlas, atlas.data);
                ESP_LOGI(TAG, "Loaded reverse Emojimaxx atlas");
            } else {
                free(atlas.data);
            }
            next_emoji_attempt = esp_timer_get_time() + 10000000;
        }
        if (frame->state == TRACK_ACTIVE && frame->art_count > 0) {
            const bool changed = generation != frame->art_generation || track_visit != frame->track_visit;
            const int64_t now = esp_timer_get_time();
            if ((changed || (canvas_available && frame->art_count > 1 && frame->speed > 0
                            && now >= next_art_rotation)) && now >= retry_art_us) {
                if (changed) rotation = 0;
                // Two reserved image buffers prevent fragmentation. Prioritize
                // replacing the visible cover over retaining a decoded next one;
                // the encoded next payload remains shared and can be decoded again.
                if (cached.pixels) {
                    album_art_release(cached.pixels);
                    cached = (album_art_t){0}; cached_key = 0;
                    next_prefetch = esp_timer_get_time() + 1000000;
                }
                if (read_art(frame, rotation++, &canvas_available)) {
                    generation = frame->art_generation;
                    track_visit = frame->track_visit;
                    retry_art_us = 0;
                    next_art_rotation = esp_timer_get_time() + 18000000;
                } else {
                    retry_art_us = esp_timer_get_time() + 5000000;
                }
            }
        } else {
            generation = track_visit = -1;
        }
        if (frame->state == TRACK_ACTIVE && frame->art_key && !frame->movie
                && esp_timer_get_time() >= next_prefetch) {
            prefetch_next_cover(&cached, &cached_key);
            next_prefetch = esp_timer_get_time() + 12000000;
        }
        vTaskDelay(pdMS_TO_TICKS(POLL_MS));
    }
}

esp_err_t player_network_start(const char *ssid, const char *password, const char *host,
                               QueueHandle_t frames, QueueHandle_t artwork)
{
    frame_queue = frames;
    art_queue = artwork;
    configured_host = player_host = host;

    wifi_events = xEventGroupCreate();
    action_queue = xQueueCreate(6, sizeof(control_request_t));
    ESP_RETURN_ON_FALSE(action_queue && xTaskCreateWithCaps(control_worker, "paf_controls", 6144,
                            NULL, 3, NULL, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT)
                        == pdPASS, ESP_ERR_NO_MEM, TAG, "control worker");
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
    network.sta.scan_method = WIFI_ALL_CHANNEL_SCAN;
    network.sta.sort_method = WIFI_CONNECT_AP_BY_SIGNAL;
    memcpy(network.sta.ssid, ssid, strlen(ssid));
    memcpy(network.sta.password, password, strlen(password));
    network.sta.threshold.authmode = *password ? WIFI_AUTH_WPA2_PSK : WIFI_AUTH_OPEN;
    network.sta.pmf_cfg.capable = true;
    ESP_RETURN_ON_ERROR(esp_wifi_set_config(WIFI_IF_STA, &network), TAG, "Wi-Fi settings");
    ESP_RETURN_ON_ERROR(esp_wifi_start(), TAG, "Wi-Fi start");
    ESP_RETURN_ON_ERROR(esp_wifi_set_ps(WIFI_PS_NONE), TAG, "Continuous Wi-Fi reception");
    // The timing buffer uses PSRAM. Keep only the active call stack in internal RAM.
    player_frame_t *frame = heap_caps_malloc(sizeof(*frame), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    ESP_RETURN_ON_FALSE(frame, ESP_ERR_NO_MEM, TAG, "playback status buffer");
    if (xTaskCreatePinnedToCore(player_worker, "paf_wifi", PLAYER_STACK_SIZE, frame, 3, NULL, 0) == pdPASS) {
        const esp_err_t swarm_result = swarm_start(inet_addr(host));
        if (swarm_result != ESP_OK) ESP_LOGW(TAG, "Peer sharing unavailable: %s", esp_err_to_name(swarm_result));
        return ESP_OK;
    }
    free(frame);
    ESP_LOGE(TAG, "Could not allocate playback worker stack, largest internal block: %u bytes",
             (unsigned)heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT));
    return ESP_ERR_NO_MEM;
}
