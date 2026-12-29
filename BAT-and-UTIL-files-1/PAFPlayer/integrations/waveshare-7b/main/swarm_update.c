#include "board.h"
#include "swarm.h"
#include "swarm_update.h"

#include <stdatomic.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "esp_http_client.h"
#include "esp_heap_caps.h"
#include "esp_image_format.h"
#include "esp_log.h"
#include "esp_ota_ops.h"
#include "esp_system.h"
#include "lwip/sockets.h"
#include "mbedtls/sha256.h"

static const char *TAG = "paf_swarm_update";
static _Atomic bool updating;
static _Atomic(unsigned char *) requested_digest;
static _Atomic uint32_t update_host;
static _Atomic unsigned update_port;

esp_err_t swarm_serve_firmware(httpd_req_t *request)
{
    if (!swarm_is_leader()) return httpd_resp_send_err(request, HTTPD_404_NOT_FOUND, NULL);
    const esp_partition_t *partition = esp_ota_get_running_partition();
    const esp_partition_pos_t position = {.offset = partition->address, .size = partition->size};
    esp_image_metadata_t image;
    if (esp_image_verify(ESP_IMAGE_VERIFY_SILENT, &position, &image) != ESP_OK) {
        return httpd_resp_send_err(request, HTTPD_500_INTERNAL_SERVER_ERROR, NULL);
    }
    char *buffer = heap_caps_malloc(4096, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (!buffer) return httpd_resp_send_err(request, HTTPD_500_INTERNAL_SERVER_ERROR, NULL);
    httpd_resp_set_type(request, "application/octet-stream");
    esp_err_t result = ESP_OK;
    for (size_t offset = 0; offset < image.image_len && result == ESP_OK;) {
        size_t length = image.image_len - offset;
        if (length > 4096) length = 4096;
        result = esp_partition_read(partition, offset, buffer, length);
        if (result == ESP_OK) result = httpd_resp_send_chunk(request, buffer, length);
        offset += length;
    }
    free(buffer);
    return result == ESP_OK ? httpd_resp_send_chunk(request, NULL, 0) : result;
}

void swarm_apply_requested_update(void)
{
    unsigned char *expected = atomic_exchange(&requested_digest, NULL);
    if (!expected) return;
    esp_err_t result = ESP_FAIL;
    esp_ota_handle_t writer = 0;
    bool writing = false;
    esp_http_client_handle_t client = NULL;
    char *buffer = NULL;
    size_t received = 0;
    mbedtls_sha256_context sha;
    mbedtls_sha256_init(&sha);
    const esp_partition_t *partition = esp_ota_get_next_update_partition(NULL);
    const uint32_t requested_host = atomic_exchange(&update_host, 0);
    const unsigned requested_port = atomic_exchange(&update_port, 0);
    const uint32_t leader = requested_host ? requested_host : swarm_remote_leader();
    char ip[INET_ADDRSTRLEN], url[80];
    if (!partition || !leader || !inet_ntop(AF_INET, &leader, ip, sizeof(ip))) goto done;
    snprintf(url, sizeof(url), "http://%s:%u/firmware", ip, requested_port ? requested_port : 36661);
    const esp_http_client_config_t config = {.url = url, .timeout_ms = 15000,
        .disable_auto_redirect = true, .buffer_size = 1024};
    client = esp_http_client_init(&config);
    buffer = heap_caps_malloc(4096, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    if (!client || !buffer || esp_http_client_open(client, 0) != ESP_OK ||
        esp_http_client_fetch_headers(client) < 0 ||
        esp_http_client_get_status_code(client) != 200 ||
        mbedtls_sha256_starts(&sha, 0) != 0) goto done;
    if (esp_ota_begin(partition, OTA_WITH_SEQUENTIAL_WRITES, &writer) != ESP_OK) goto done;
    writing = true;
    for (;;) {
        const int count = esp_http_client_read(client, buffer, 4096);
        if (count < 0) goto done;
        if (!count) break;
        if ((size_t)count > partition->size - received ||
            mbedtls_sha256_update(&sha, (const unsigned char *)buffer, count) != 0 ||
            esp_ota_write(writer, buffer, count) != ESP_OK) goto done;
        received += count;
    }
    unsigned char actual[32];
    if (!received || !esp_http_client_is_complete_data_received(client) ||
        mbedtls_sha256_finish(&sha, actual) != 0 || memcmp(expected, actual, sizeof(actual))) goto done;
    writing = false;
    result = esp_ota_end(writer);
    if (result == ESP_OK) result = esp_ota_set_boot_partition(partition);

done:
    if (result != ESP_OK) ESP_LOGW(TAG, "Update transfer failed: bytes=%u, HTTP=%d, errno=%d, complete=%d",
        (unsigned)received, client ? esp_http_client_get_status_code(client) : 0,
        client ? esp_http_client_get_errno(client) : 0,
        client ? esp_http_client_is_complete_data_received(client) : 0);
    if (writing) esp_ota_abort(writer);
    if (client) esp_http_client_cleanup(client);
    mbedtls_sha256_free(&sha);
    free(buffer);
    free(expected);
    if (result == ESP_OK) {
        ESP_LOGI(TAG, "Verified peer firmware. Restarting.");
        display_board_reboot("Verified firmware update; restarting into the updated app");
    }
    ESP_LOGW(TAG, "Peer update failed. Check the leader, release digest and OTA partition layout.");
    atomic_store(&updating, false);
}

bool swarm_update_from(const char *digest, uint32_t host, unsigned port)
{
    unsigned char *expected = malloc(32);
    if (!expected) return false;
    if (strlen(digest) != 64) {
        free(expected);
        return false;
    }
    for (unsigned i = 0; i < 32; ++i) {
        const char hex[] = {digest[2*i], digest[2*i+1], 0};
        if (strspn(hex, "0123456789abcdefABCDEF") != 2) {
            free(expected);
            return false;
        }
        expected[i] = strtoul(hex, NULL, 16);
    }
    if (atomic_exchange(&updating, true)) {
        free(expected);
        return false;
    }
    atomic_store(&update_host, host);
    atomic_store(&update_port, port);
    atomic_store(&requested_digest, expected);
    ESP_LOGI(TAG, "Peer update queued");
    return true;
}

void swarm_update_request(const char *digest)
{
    swarm_update_from(digest, 0, 0);
}

void swarm_confirm_boot(void)
{
    const esp_partition_t *running = esp_ota_get_running_partition();
    esp_ota_img_states_t state;
    if (esp_ota_get_state_partition(running, &state) == ESP_OK && state == ESP_OTA_IMG_PENDING_VERIFY) {
        esp_ota_mark_app_valid_cancel_rollback();
    }
}
