#include "swarm.h"
#include "swarm_election.h"
#include "swarm_update.h"
#include "board.h"
#include "text_shadow.h"

#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "esp_heap_caps.h"
#include "esp_http_server.h"
#include "esp_mac.h"
#include "esp_app_desc.h"
#include "esp_system.h"
#include "esp_wifi.h"
#include "esp_timer.h"
#include "freertos/FreeRTOS.h"
#include "freertos/idf_additions.h"
#include "freertos/semphr.h"
#include "freertos/task.h"
#include "lwip/sockets.h"

enum { SWARM_PORT = 36660, HTTP_PORT = 36661, LEASE_MS = 3000 };
enum { STATUS, CURRENT_ART, NEXT_ART, EMOJI, PAYLOAD_COUNT };

typedef struct {
    uint32_t magic;
    uint32_t group;
    uint64_t node;
    uint64_t touch;
} announce_t;

typedef struct {
    unsigned references;
    size_t size;
    int64_t fetched_us;
    double server_time;
    unsigned local_clock;
    char *bytes;
    bool owns_bytes;
} payload_t;

static _Atomic bool online;
static _Atomic bool touched;
static _Atomic bool elected;
static _Atomic uint32_t remote_leader;
static SemaphoreHandle_t cache_lock;
static payload_t *cache[PAYLOAD_COUNT];
static uint32_t group_id;
static uint64_t self_id;
static _Atomic uint32_t snapshot_until;
static swarm_header_theme_t shared_header, seen_header;
static bool header_pending;

typedef struct {
    uint32_t magic;
    uint32_t group;
    swarm_header_theme_t theme;
} header_packet_t;

static bool newer_header(const swarm_header_theme_t *a, const swarm_header_theme_t *b)
{
    return a->revision > b->revision ||
           (a->revision == b->revision && a->author > b->author);
}

void swarm_header_seen(const swarm_header_theme_t *theme)
{
    if (!cache_lock) return;
    xSemaphoreTake(cache_lock, portMAX_DELAY);
    if (newer_header(theme, &seen_header)) seen_header = *theme;
    xSemaphoreGive(cache_lock);
}

bool swarm_header_publish(const uint32_t colors[HEADER_COLOR_COUNT], swarm_header_theme_t *published)
{
    if (!cache_lock || !atomic_load(&online) || !self_id) return false;
    xSemaphoreTake(cache_lock, portMAX_DELAY);
    const uint64_t revision = shared_header.revision > seen_header.revision ?
        shared_header.revision : seen_header.revision;
    shared_header.revision = revision + 1;
    shared_header.author = self_id;
    memcpy(shared_header.colors, colors, sizeof(shared_header.colors));
    seen_header = shared_header;
    *published = shared_header;
    header_pending = false;
    xSemaphoreGive(cache_lock);
    return true;
}

bool swarm_header_receive(swarm_header_theme_t *theme)
{
    if (!cache_lock) return false;
    xSemaphoreTake(cache_lock, portMAX_DELAY);
    const bool pending = header_pending;
    if (pending) *theme = shared_header;
    header_pending = false;
    xSemaphoreGive(cache_lock);
    return pending;
}

void swarm_arm_snapshot(void)
{
    atomic_store(&snapshot_until, (uint32_t)(esp_timer_get_time() / 1000) + 20000);
}

static esp_err_t send_snapshot(const uint8_t *pixels, size_t stride, void *context)
{
    httpd_req_t *request = context;
    const size_t row_bytes = SCREEN_WIDTH * sizeof(uint16_t);
    httpd_resp_set_type(request, "application/octet-stream");
    if (stride == row_bytes) {
        return httpd_resp_send(request, (const char *)pixels, row_bytes * SCREEN_HEIGHT);
    }
    for (size_t row = 0; row < SCREEN_HEIGHT; ++row) {
        esp_err_t result = httpd_resp_send_chunk(request, (const char *)pixels + row * stride, row_bytes);
        if (result != ESP_OK) return result;
    }
    return httpd_resp_send_chunk(request, NULL, 0);
}

static esp_err_t peer_snapshot(httpd_req_t *request)
{
    const uint32_t until = atomic_exchange(&snapshot_until, 0);
    if (!until || (int32_t)(until - (uint32_t)(esp_timer_get_time() / 1000)) <= 0) {
        return httpd_resp_send_err(request, HTTPD_404_NOT_FOUND, NULL);
    }
    for (unsigned attempt = 0; attempt < 4; ++attempt) {
        const esp_err_t result = display_board_read_frame(send_snapshot, request);
        if (result != ESP_ERR_TIMEOUT && result != ESP_ERR_INVALID_STATE) return result;
        vTaskDelay(pdMS_TO_TICKS(80));
    }
    return httpd_resp_send_err(request, HTTPD_500_INTERNAL_SERVER_ERROR, "Framebuffer unavailable");
}

static int payload_index(const char *path)
{
    if (strcmp(path, "/api/status") == 0) return STATUS;
    if (strcmp(path, "/api/waveshare/next-art") == 0) return NEXT_ART;
    if (strcmp(path, "/api/waveshare-emoji") == 0) return EMOJI;
    if (strcmp(path, "/api/art") == 0 || strncmp(path, "/api/art?", 9) == 0) return CURRENT_ART;
    return -1;
}

static void release_payload(payload_t *payload)
{
    if (payload && --payload->references == 0) {
        if (payload->owns_bytes) free(payload->bytes);
        free(payload);
    }
}

static void replace_payload(int index, payload_t *payload)
{
    xSemaphoreTake(cache_lock, portMAX_DELAY);
    release_payload(cache[index]);
    cache[index] = payload;
    xSemaphoreGive(cache_lock);
}

void swarm_clear_art(void)
{
    if (cache_lock) replace_payload(CURRENT_ART, NULL);
}

void swarm_publish(const char *path, const void *data, size_t size,
                   double server_time, unsigned local_clock)
{
    const int index = payload_index(path);
    if (!cache_lock || index < 0 || !size || !atomic_load(&elected)) return;
    payload_t *payload = heap_caps_malloc(sizeof(*payload) + size, MALLOC_CAP_SPIRAM);
    if (!payload) return;
    *payload = (payload_t){.references = 1, .size = size, .server_time = server_time,
                          .local_clock = local_clock, .fetched_us = esp_timer_get_time(),
                          .bytes = (char *)(payload + 1)};
    memcpy(payload->bytes, data, size);
    replace_payload(index, payload);
}

bool swarm_publish_owned(const char *path, uint8_t **data, size_t size,
                         double server_time, unsigned local_clock)
{
    const int index = payload_index(path);
    if (!data || !*data || !size || !cache_lock || index < 0 || !atomic_load(&elected)) return false;
    payload_t *payload = heap_caps_malloc(sizeof(*payload), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (!payload) return false;
    *payload = (payload_t){.references = 1, .size = size, .server_time = server_time,
        .local_clock = local_clock, .fetched_us = esp_timer_get_time(),
        .bytes = (char *)*data, .owns_bytes = true};
    *data = NULL;
    replace_payload(index, payload);
    return true;
}

static esp_err_t peer_get(httpd_req_t *request)
{
    const int index = payload_index(request->uri);
    if (index < 0 || !atomic_load(&elected)) {
        return httpd_resp_send_err(request, HTTPD_404_NOT_FOUND, NULL);
    }
    xSemaphoreTake(cache_lock, portMAX_DELAY);
    payload_t *payload = cache[index];
    if (payload) ++payload->references;
    xSemaphoreGive(cache_lock);
    if (!payload) return httpd_resp_send_err(request, HTTPD_404_NOT_FOUND, NULL);
    const int64_t age_us = esp_timer_get_time() - payload->fetched_us;
    esp_err_t result;
    if ((index == STATUS && age_us > 4000000) || (index == NEXT_ART && age_us > 20000000)) {
        httpd_resp_set_status(request, "503 Service Unavailable");
        result = httpd_resp_sendstr(request, "The cached payload expired");
    } else {
        char timestamp[32], clock[16];
        if (index == STATUS && payload->server_time > 0) {
            snprintf(timestamp, sizeof(timestamp), "%.6f", payload->server_time + age_us / 1000000.0);
            httpd_resp_set_hdr(request, "X-PAF-Server-Time", timestamp);
        }
        if (index == STATUS && payload->local_clock) {
            snprintf(clock, sizeof(clock), "%u",
                     (unsigned)((payload->local_clock - 1 + age_us / 1000000) % 86400));
            httpd_resp_set_hdr(request, "X-PAF-Local-Seconds", clock);
        }
        result = httpd_resp_send(request, payload->bytes, payload->size);
    }
    xSemaphoreTake(cache_lock, portMAX_DELAY);
    release_payload(payload);
    xSemaphoreGive(cache_lock);
    return result;
}

void swarm_online(bool connected)
{
    atomic_store(&online, connected);
    if (!connected) {
        atomic_store(&remote_leader, 0);
        atomic_store(&elected, false);
    }
}

void swarm_touch(void)
{
    atomic_store(&touched, true);
}

uint32_t swarm_remote_leader(void)
{
    return atomic_load(&remote_leader);
}

bool swarm_is_leader(void)
{
    return atomic_load(&elected);
}

static void election_worker(void *context)
{
    self_id = *(uint64_t *)context;
    free(context);
    swarm_election_t election;
    swarm_election_init(&election, self_id);
    uint32_t addresses[SWARM_PEER_LIMIT] = {0};
    const struct sockaddr_in broadcast = {.sin_family = AF_INET, .sin_port = htons(SWARM_PORT),
                                          .sin_addr.s_addr = INADDR_BROADCAST};
    const struct sockaddr_in local = {.sin_family = AF_INET, .sin_port = htons(SWARM_PORT)};
    const uint32_t magic = UINT32_C(0x31574150);
    const uint32_t theme_magic = UINT32_C(0x31544850);
    int fd = -1;
    int64_t last_send = 0;
    for (;;) {
        if (!atomic_load(&online)) {
            if (fd >= 0) close(fd);
            fd = -1;
            memset(election.peers, 0, sizeof(election.peers));
            vTaskDelay(pdMS_TO_TICKS(100));
            continue;
        }
        if (fd < 0) {
            fd = socket(AF_INET, SOCK_DGRAM, IPPROTO_UDP);
            int enabled = 1;
            if (fd < 0 || setsockopt(fd, SOL_SOCKET, SO_BROADCAST, &enabled, sizeof(enabled)) < 0 ||
                bind(fd, (const struct sockaddr *)&local, sizeof(local)) < 0) {
                if (fd >= 0) close(fd);
                fd = -1;
                vTaskDelay(pdMS_TO_TICKS(1000));
                continue;
            }
            last_send = 0;
        }
        const int64_t now = esp_timer_get_time() / 1000;
        for (unsigned i = 0; i < SWARM_PEER_LIMIT; ++i) {
            if (election.peers[i].present && now - election.peers[i].last_seen_ms > LEASE_MS) {
                election.peers[i].present = false;
                addresses[i] = 0;
            }
        }
        for (unsigned packet = 0; packet < 24; ++packet) {
            union { announce_t announce; header_packet_t header; } packet_data;
            struct sockaddr_in peer;
            socklen_t length = sizeof(peer);
            const int count = recvfrom(fd, &packet_data, sizeof(packet_data), MSG_DONTWAIT,
                                       (struct sockaddr *)&peer, &length);
            if (count < 0) break;
            if (count == (int)sizeof(header_packet_t) && packet_data.header.magic == theme_magic &&
                packet_data.header.group == group_id) {
                bool known = false;
                for (unsigned i = 0; i < SWARM_PEER_LIMIT; ++i) {
                    if (election.peers[i].present && addresses[i] == peer.sin_addr.s_addr) known = true;
                }
                const swarm_header_theme_t *incoming = &packet_data.header.theme;
                bool valid = incoming->revision && incoming->author;
                for (unsigned i = 0; i < HEADER_COLOR_COUNT; ++i) valid &= incoming->colors[i] <= 0xffffff;
                if (known && valid) {
                    xSemaphoreTake(cache_lock, portMAX_DELAY);
                    if (newer_header(incoming, &shared_header)) shared_header = *incoming;
                    if (newer_header(incoming, &seen_header)) {
                        seen_header = *incoming;
                        header_pending = true;
                    }
                    xSemaphoreGive(cache_lock);
                }
                continue;
            }
            const announce_t message = packet_data.announce;
            if (count != (int)sizeof(message) || message.magic != magic || message.group != group_id ||
                !swarm_election_observe(&election, message.node, message.touch, now)) continue;
            for (unsigned i = 0; i < SWARM_PEER_LIMIT; ++i) {
                if (election.peers[i].present && election.peers[i].id == message.node) {
                    addresses[i] = peer.sin_addr.s_addr;
                    break;
                }
            }
        }
        const bool new_touch = atomic_exchange(&touched, false);
        if (new_touch) swarm_election_touch(&election);
        if (new_touch || !last_send || now - last_send >= 500) {
            const announce_t message = {magic, group_id, self_id, election.touch_sequence};
            sendto(fd, &message, sizeof(message), 0, (const struct sockaddr *)&broadcast, sizeof(broadcast));
            xSemaphoreTake(cache_lock, portMAX_DELAY);
            const header_packet_t theme = {theme_magic, group_id, shared_header};
            xSemaphoreGive(cache_lock);
            if (theme.theme.revision) {
                sendto(fd, &theme, sizeof(theme), 0, (const struct sockaddr *)&broadcast, sizeof(broadcast));
            }
            last_send = now;
        }
        const uint64_t leader = swarm_election_leader(&election, now, LEASE_MS);
        uint32_t address = 0;
        for (unsigned i = 0; i < SWARM_PEER_LIMIT && leader != self_id; ++i) {
            if (election.peers[i].present && election.peers[i].id == leader) address = addresses[i];
        }
        const bool was_leader = atomic_exchange(&elected, leader == self_id);
        if (was_leader && leader != self_id) {
            for (unsigned i = 0; i < PAYLOAD_COUNT; ++i) replace_payload(i, NULL);
        }
        atomic_store(&remote_leader, address);
        vTaskDelay(pdMS_TO_TICKS(50));
    }
}


static void reboot_worker(void *unused)
{
    vTaskDelay(pdMS_TO_TICKS(700));
    display_board_reboot("Reboot requested from PAFPlayer fleet controls");
}

static esp_err_t device_info(httpd_req_t *request)
{
    char response[900], leader[INET_ADDRSTRLEN] = "";
    display_scanout_stats_t scanout;
    display_board_scanout_stats(&scanout);
    unsigned shadow_hits, shadow_misses, shadow_bytes;
    text_shadow_stats(&shadow_hits, &shadow_misses, &shadow_bytes);
    wifi_ap_record_t ap = {.rssi = -127};
    esp_wifi_sta_get_ap_info(&ap);
    uint32_t address = swarm_remote_leader();
    if (address) inet_ntop(AF_INET, &address, leader, sizeof(leader));
    snprintf(response, sizeof(response),
        "{\"id\":\"%012llx\",\"version\":\"%s\",\"leader\":%s,\"upstream\":\"%s\",\"uptime_ms\":%llu,\"rssi\":%d,\"internal_free\":%u,\"internal_largest\":%u,\"psram_free\":%u,\"rgb_frames\":%u,\"rgb_underruns\":%u,\"rgb_max_frame_us\":%u,\"shadow_hits\":%u,\"shadow_misses\":%u,\"shadow_bytes\":%u,\"rgb_first_underrun_ms\":%u,\"rgb_last_eof\":%u,\"rgb_expected_eof\":%u,\"boot_count\":%u,\"boot_reason\":\"%s\"}",
        (unsigned long long)self_id, esp_app_get_description()->version,
        swarm_is_leader() ? "true" : "false", leader,
        (unsigned long long)(esp_timer_get_time() / 1000), ap.rssi,
        (unsigned)heap_caps_get_free_size(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT),
        (unsigned)heap_caps_get_largest_free_block(MALLOC_CAP_INTERNAL | MALLOC_CAP_8BIT),
        (unsigned)heap_caps_get_free_size(MALLOC_CAP_SPIRAM), (unsigned)scanout.frames,
        (unsigned)scanout.underruns, (unsigned)scanout.max_frame_us,
        shadow_hits, shadow_misses, shadow_bytes,
        (unsigned)scanout.first_underrun_ms, (unsigned)scanout.last_eof, (unsigned)scanout.expected_eof,
        display_board_boot_count(), display_board_boot_reason());
    httpd_resp_set_type(request, "application/json");
    return httpd_resp_sendstr(request, response);
}

static esp_err_t device_control(httpd_req_t *request)
{
    struct sockaddr_storage peer;
    socklen_t size = sizeof(peer);
    uint32_t source = 0;
    if (getpeername(httpd_req_to_sockfd(request), (struct sockaddr *)&peer, &size) == 0) {
        if (peer.ss_family == AF_INET) source = ((struct sockaddr_in *)&peer)->sin_addr.s_addr;
        else if (peer.ss_family == AF_INET6) {
            const struct sockaddr_in6 *v6 = (const struct sockaddr_in6 *)&peer;
            if (IN6_IS_ADDR_V4MAPPED(&v6->sin6_addr)) memcpy(&source, &v6->sin6_addr.s6_addr[12], sizeof(source));
        }
    }
    if (!source || source != group_id || httpd_req_get_hdr_value_len(request, "Origin")) {
        return httpd_resp_send_err(request, HTTPD_403_FORBIDDEN, "Use the configured PAFPlayer fleet interface");
    }
    httpd_resp_set_type(request, "application/json");
    if (!strcmp(request->uri, "/manage/screenshot")) {
        swarm_arm_snapshot();
        return httpd_resp_sendstr(request, "{\"accepted\":true}");
    }
    if (!strcmp(request->uri, "/manage/reboot")) {
        if (xTaskCreateWithCaps(reboot_worker, "fleet_reboot", 2048, NULL, 2, NULL,
                MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT) != pdPASS)
            return httpd_resp_send_err(request, HTTPD_500_INTERNAL_SERVER_ERROR, "Busy");
        return httpd_resp_sendstr(request, "{\"accepted\":true}");
    }
    if (strcmp(request->uri, "/manage/update") || request->content_len != 64)
        return httpd_resp_send_err(request, HTTPD_400_BAD_REQUEST, "Expected a release SHA-256 digest");
    char digest[65];
    unsigned received = 0;
    while (received < 64) {
        int count = httpd_req_recv(request, digest + received, 64 - received);
        if (count <= 0) return ESP_FAIL;
        received += count;
    }
    digest[64] = 0;
    unsigned source_port = 36662;
    char port_text[8];
    if (httpd_req_get_hdr_value_len(request, "X-PAF-Firmware-Port")) {
        if (httpd_req_get_hdr_value_str(request, "X-PAF-Firmware-Port", port_text, sizeof(port_text)) != ESP_OK)
            return httpd_resp_send_err(request, HTTPD_400_BAD_REQUEST, "Invalid firmware server port");
        char *end;
        const unsigned long number = strtoul(port_text, &end, 10);
        if (!*port_text || *end || number < 1 || number > 65535)
            return httpd_resp_send_err(request, HTTPD_400_BAD_REQUEST, "Invalid firmware server port");
        source_port = number;
    }
    if (!swarm_update_from(digest, group_id, source_port)) {
        httpd_resp_set_status(request, "409 Conflict");
        return httpd_resp_sendstr(request, "{\"accepted\":false,\"error\":\"Invalid digest or update already running\"}");
    }
    return httpd_resp_sendstr(request, "{\"accepted\":true}");
}

esp_err_t swarm_start(uint32_t group)
{
    uint8_t mac[6];
    esp_err_t result = esp_read_mac(mac, ESP_MAC_WIFI_STA);
    if (result != ESP_OK) return result;
    uint64_t *id = malloc(sizeof(*id));
    if (!id) return ESP_ERR_NO_MEM;
    *id = 0;
    for (unsigned i = 0; i < sizeof(mac); ++i) *id = (*id << 8) | mac[i];
    group_id = group;
    cache_lock = xSemaphoreCreateMutex();
    if (!cache_lock) {
        free(id);
        return ESP_ERR_NO_MEM;
    }
    httpd_handle_t server;
    httpd_config_t config = HTTPD_DEFAULT_CONFIG();
    config.server_port = HTTP_PORT;
    config.max_open_sockets = 5;
    config.max_uri_handlers = 10;
    config.lru_purge_enable = true;
    config.send_wait_timeout = 15;
    config.uri_match_fn = httpd_uri_match_wildcard;
    result = httpd_start(&server, &config);
    if (result == ESP_OK) {
        const httpd_uri_t route = {.uri = "/api/*", .method = HTTP_GET, .handler = peer_get};
        result = httpd_register_uri_handler(server, &route);
        if (result == ESP_OK) {
            const httpd_uri_t update_route = {.uri = "/firmware", .method = HTTP_GET,
                                               .handler = swarm_serve_firmware};
            result = httpd_register_uri_handler(server, &update_route);
        }
        if (result == ESP_OK) {
            const httpd_uri_t snapshot = {.uri = "/screen", .method = HTTP_GET, .handler = peer_snapshot};
            result = httpd_register_uri_handler(server, &snapshot);
        }
        if (result == ESP_OK) {
            const httpd_uri_t info = {.uri = "/device", .method = HTTP_GET, .handler = device_info};
            result = httpd_register_uri_handler(server, &info);
        }
        if (result == ESP_OK) {
            const httpd_uri_t manage = {.uri = "/manage/*", .method = HTTP_POST, .handler = device_control};
            result = httpd_register_uri_handler(server, &manage);
        }
        if (result == ESP_OK && xTaskCreateWithCaps(election_worker, "paf_swarm", 4096,
                id, 3, NULL, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT) == pdPASS) return ESP_OK;
        httpd_stop(server);
    }
    vSemaphoreDelete(cache_lock);
    cache_lock = NULL;
    free(id);
    return result == ESP_OK ? ESP_ERR_NO_MEM : result;
}
