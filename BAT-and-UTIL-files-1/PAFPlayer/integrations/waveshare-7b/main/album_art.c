#include "player.h"
#include "board.h"

#include <stdlib.h>
#include "esp_heap_caps.h"
#include "jpeg_decoder.h"
#include "art_scale.h"
#include <stdatomic.h>

enum { ART_BUFFER_BYTES = SCREEN_WIDTH * SCREEN_HEIGHT * 2 };
static uint8_t *art_buffers;
static atomic_bool art_buffer_used[2];

bool album_art_buffers_init(void)
{
    if (!art_buffers) art_buffers = heap_caps_aligned_alloc(64, ART_BUFFER_BYTES * 2,
        MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
    return art_buffers != NULL;
}

static uint8_t *art_buffer_allocate(size_t bytes)
{
    if (art_buffers && bytes <= ART_BUFFER_BYTES) {
        for (unsigned i = 0; i < 2; ++i) {
            bool unused = false;
            if (atomic_compare_exchange_strong(&art_buffer_used[i], &unused, true))
                return art_buffers + i * ART_BUFFER_BYTES;
        }
        return NULL;
    }
    return heap_caps_malloc(bytes, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
}

void album_art_release(uint8_t *pixels)
{
    if (!pixels) return;
    for (unsigned i = 0; i < 2; ++i) {
        if (art_buffers && pixels == art_buffers + i * ART_BUFFER_BYTES) {
            atomic_store(&art_buffer_used[i], false);
            return;
        }
    }
    free(pixels);
}

#define STBI_ONLY_JPEG
#define STBI_ONLY_PNG
#define STBI_NO_STDIO
#define STBI_NO_SIMD
#define STBI_MAX_DIMENSIONS 2048
#define STBI_MALLOC(bytes) heap_caps_malloc((bytes), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT)
#define STBI_REALLOC(ptr, bytes) heap_caps_realloc((ptr), (bytes), MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT)
#define STBI_FREE(ptr) free(ptr)
#define STB_IMAGE_IMPLEMENTATION
#include "third_party/stb_image.h"

static bool allocate_display_image(album_art_t *art, int width, int height)
{
    if (width < 1 || height < 1) return false;
    const bool width_limited = width * SCREEN_HEIGHT >= height * SCREEN_WIDTH;
    const int fitted_width = width_limited ? SCREEN_WIDTH : width * SCREEN_HEIGHT / height;
    const int fitted_height = width_limited ? height * SCREEN_WIDTH / width : SCREEN_HEIGHT;
    if (!fitted_width || !fitted_height) return false;

    const int stride = (fitted_width * 2 + 3) & ~3;
    uint8_t *pixels = art_buffer_allocate((size_t)fitted_height * stride);
    if (!pixels) return false;
    art->width = fitted_width;
    art->height = fitted_height;
    art->stride = stride;
    art->pixels = pixels;
    return true;
}

static bool decode_scaled_jpeg(const uint8_t *data, size_t size, album_art_t *art)
{
    esp_jpeg_image_cfg_t config = {
        .indata = (uint8_t *)data,
        .indata_size = size,
        .out_format = JPEG_IMAGE_FORMAT_RGB565,
        .out_scale = JPEG_IMAGE_SCALE_0,
    };
    esp_jpeg_image_output_t image;
    if (esp_jpeg_get_image_info(&config, &image) != ESP_OK) return false;
    const int longest = image.width > image.height ? image.width : image.height;
    if (longest < 1 || longest > 4096) return false;
    const bool wide = image.width * SCREEN_HEIGHT >= image.height * SCREEN_WIDTH;
    const int source_extent = wide ? image.width : image.height;
    const int target_extent = wide ? SCREEN_WIDTH : SCREEN_HEIGHT;
    if (source_extent >= target_extent * 8) config.out_scale = JPEG_IMAGE_SCALE_1_8;
    else if (source_extent >= target_extent * 4) config.out_scale = JPEG_IMAGE_SCALE_1_4;
    else if (source_extent >= target_extent * 2) config.out_scale = JPEG_IMAGE_SCALE_1_2;
    if (esp_jpeg_get_image_info(&config, &image) != ESP_OK || !image.output_len) return false;
    config.outbuf_size = image.output_len;
    config.outbuf = art_buffer_allocate(config.outbuf_size);
    if (!config.outbuf) return false;

    if (esp_jpeg_decode(&config, &image) != ESP_OK) {
        album_art_release(config.outbuf);
        return false;
    }
    const bool width_limited = image.width * SCREEN_HEIGHT >= image.height * SCREEN_WIDTH;
    const int fitted_width = width_limited ? SCREEN_WIDTH : image.width * SCREEN_HEIGHT / image.height;
    const int fitted_height = width_limited ? image.height * SCREEN_WIDTH / image.width : SCREEN_HEIGHT;
    // The server canvas is already native RGB565 size. Transfer ownership of
    // the decoded buffer instead of allocating/copying another full image.
    if (fitted_width == image.width && fitted_height == image.height && !(image.width & 1)) {
        art->width = image.width;
        art->height = image.height;
        art->stride = image.width * 2;
        art->pixels = config.outbuf;
        return true;
    }
    const unsigned fitted_stride = (fitted_width * 2 + 3) & ~3;
    const bool reserved = art_buffers && (config.outbuf == art_buffers ||
        config.outbuf == art_buffers + ART_BUFFER_BYTES);
    if (reserved && (size_t)fitted_stride * fitted_height <= ART_BUFFER_BYTES &&
            art_scale_expand_565((uint16_t *)config.outbuf, image.width, image.height,
                fitted_width, fitted_height, fitted_stride / 2)) {
        art->width = fitted_width; art->height = fitted_height;
        art->stride = fitted_stride; art->pixels = config.outbuf;
        return true;
    }
    if (!allocate_display_image(art, image.width, image.height)) {
        album_art_release(config.outbuf);
        return false;
    }
    const uint16_t *source = (const uint16_t *)config.outbuf;
    for (int y = 0; y < art->height; ++y) {
        const uint16_t *row = source + (y * image.height / art->height) * image.width;
        uint16_t *destination = (uint16_t *)(art->pixels + y * art->stride);
        for (int x = 0; x < art->width; ++x) {
            destination[x] = row[x * image.width / art->width];
        }
    }
    album_art_release(config.outbuf);
    return true;
}

bool album_art_decode(const uint8_t *data, size_t size, album_art_t *art)
{
    if (!size || size > INT32_MAX) return false;

    // Baseline JPEG can be reduced during decode. Avoid holding a full-size RGB
    // cover in PSRAM along with both RGB display framebuffers.
    if (size > 2 && data[0] == 0xff && data[1] == 0xd8 && decode_scaled_jpeg(data, size, art)) {
        return true;
    }

    int width, height, channels;
    if (!stbi_info_from_memory(data, (int)size, &width, &height, &channels)
            || width < 1 || height < 1 || (uint64_t)width * height > 1200000) {
        return false;
    }
    uint8_t *rgb = stbi_load_from_memory(data, (int)size, &width, &height, &channels, 3);
    if (!rgb) return false;
    if (!allocate_display_image(art, width, height)) {
        stbi_image_free(rgb);
        return false;
    }
    for (int y = 0; y < art->height; ++y) {
        uint16_t *row = (uint16_t *)(art->pixels + y * art->stride);
        const uint8_t *source = rgb + ((y * height / art->height) * width) * 3;
        for (int x = 0; x < art->width; ++x) {
            const uint8_t *pixel = source + (x * width / art->width) * 3;
            row[x] = ((uint16_t)(pixel[0] & 0xf8) << 8) | ((uint16_t)(pixel[1] & 0xfc) << 3) | (pixel[2] >> 3);
        }
    }
    stbi_image_free(rgb);
    return true;
}
