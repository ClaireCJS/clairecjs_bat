#include "board.h"
#include "swarm.h"
#include "lyric_layout.h"
#include "esp_lv_adapter.h"

#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "driver/uart.h"
#include "esp_heap_caps.h"
#include "esp_jpeg_enc.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/idf_additions.h"
#include "freertos/task.h"
#include "mbedtls/base64.h"

static const char *TAG = "paf_capture";
enum { PIXEL_BYTES = SCREEN_WIDTH * SCREEN_HEIGHT * 2, JPEG_CAPACITY = 512 * 1024, CHUNK_BYTES = 192 };

static void capture_screen(void)
{
    const uint32_t caps = MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT;
    uint8_t *pixels = heap_caps_aligned_alloc(16, PIXEL_BYTES, caps);
    uint8_t *jpeg = heap_caps_aligned_alloc(16, JPEG_CAPACITY, caps);
    jpeg_enc_handle_t encoder = NULL;
    int jpeg_size = 0;
    if (pixels && jpeg && display_board_copy_frame(pixels)) {
        jpeg_enc_config_t config = DEFAULT_JPEG_ENC_CONFIG();
        config.width = SCREEN_WIDTH;
        config.height = SCREEN_HEIGHT;
        config.src_type = JPEG_PIXEL_FORMAT_RGB565_LE;
        config.quality = 75;
        if (jpeg_enc_open(&config, &encoder) == JPEG_ERR_OK) {
            if (jpeg_enc_process(encoder, pixels, PIXEL_BYTES, jpeg, JPEG_CAPACITY, &jpeg_size) != JPEG_ERR_OK) {
                jpeg_size = 0;
            }
            jpeg_enc_close(encoder);
        }
    }
    free(pixels);
    if (jpeg_size <= 0 || jpeg_size > JPEG_CAPACITY) {
        free(jpeg);
        puts("PAFSHOT ERROR framebuffer unavailable");
        return;
    }

    printf("PAFSHOT BEGIN %d\n", jpeg_size);
    for (int offset = 0; offset < jpeg_size; offset += CHUNK_BYTES) {
        unsigned char encoded[CHUNK_BYTES * 4 / 3 + 1];
        const int remaining = jpeg_size - offset;
        const int count = remaining < CHUNK_BYTES ? remaining : CHUNK_BYTES;
        size_t encoded_size;
        if (mbedtls_base64_encode(encoded, sizeof(encoded), &encoded_size, jpeg + offset, count) != 0) break;
        printf("PAFSHOT DATA %.*s\n", (int)encoded_size, (const char *)encoded);
        vTaskDelay(1);
    }
    puts("PAFSHOT END");
    free(jpeg);
}

static void capture_worker(void *context)
{
    if (!uart_is_driver_installed(UART_NUM_0)
            && uart_driver_install(UART_NUM_0, 512, 0, 0, NULL, 0) != ESP_OK) {
        ESP_LOGW(TAG, "USB screenshot command unavailable");
        vTaskDeleteWithCaps(NULL);
        return;
    }
    const char request[] = "PAF_SCREENSHOT";
    static const char update[] = "PAF_UPDATE ";
    char command[sizeof(update) + 64];
    size_t length = 0;
    for (;;) {
        uint8_t byte;
        if (uart_read_bytes(UART_NUM_0, &byte, 1, portMAX_DELAY) != 1) continue;
        if (byte == '\n' || byte == '\r') {
            if (length == sizeof(request) - 1 && !memcmp(command, request, length)) capture_screen();
            if (length == 10 && !memcmp(command, "PAF_RESYNC", length)) display_board_resync();
            if (length == 9 && !memcmp(command, "PAF_STATS", length)) {
                display_scanout_stats_t stats;
                display_board_scanout_stats(&stats);
                printf("PAFSTATS frames=%u underruns=%u max_frame_us=%u\n",
                    (unsigned)stats.frames, (unsigned)stats.underruns, (unsigned)stats.max_frame_us);
            }
            if (length == 15 && !memcmp(command, "PAF_LAYOUT_TEST", length)) {
                if (esp_lv_adapter_lock(2000) == ESP_OK) {
                    unsigned mismatches = lyric_layout_self_test();
                    esp_lv_adapter_unlock();
                    printf("PAFLAYOUT mismatches=%u\n", mismatches);
                }
            }
            if (length == 12 && !memcmp(command, "PAF_SHOT_ARM", length)) {
                swarm_arm_snapshot();
                puts("PAFSHOT HTTP READY");
            }
            if (length == sizeof(update) - 1 + 64 && !memcmp(command, update, sizeof(update) - 1)) {
                command[length] = '\0';
                swarm_update_request(command + sizeof(update) - 1);
            }
            length = 0;
        } else if (length < sizeof(command)) {
            command[length++] = (char)byte;
        }
    }
}

void display_capture_start(void)
{
    if (xTaskCreateWithCaps(capture_worker, "paf_capture", 6144, NULL, 2, NULL,
                            MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT) != pdPASS) {
        ESP_LOGW(TAG, "Could not allocate USB screenshot task");
    }
}
