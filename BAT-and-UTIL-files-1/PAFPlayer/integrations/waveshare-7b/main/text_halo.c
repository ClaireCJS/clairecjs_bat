#include "text_halo.h"
#include <stdlib.h>
#ifdef ESP_PLATFORM
#include "esp_heap_caps.h"
#endif

bool text_halo_apply(uint8_t *alpha, unsigned width, unsigned height, unsigned stride)
{
    if (!alpha || !width || !height || stride < width) return false;
    const size_t bytes = (size_t)width * height;
#ifdef ESP_PLATFORM
    uint8_t *work = heap_caps_malloc(bytes * 2, MALLOC_CAP_SPIRAM | MALLOC_CAP_8BIT);
#else
    uint8_t *work = malloc(bytes * 2);
#endif
    if (!work) return false;
    uint8_t *temp = work + bytes;
    for (unsigned y = 0; y < height; ++y)
        for (unsigned x = 0; x < width; ++x) work[y * width + x] = alpha[y * stride + x];
    /* Three radius-two box passes approximate a Gaussian, with zero outside
       each glyph. Keep the dense outline while strengthening the soft skirt. */
    for (unsigned pass = 0; pass < 3; ++pass) {
        for (unsigned y = 0; y < height; ++y) {
            unsigned sum = 0;
            for (unsigned x = 0; x < width && x <= 2; ++x) sum += work[y * width + x];
            for (unsigned x = 0; x < width; ++x) {
                temp[y * width + x] = (sum + 2) / 5;
                if (x >= 2) sum -= work[y * width + x - 2];
                if (x + 3 < width) sum += work[y * width + x + 3];
            }
        }
        for (unsigned x = 0; x < width; ++x) {
            unsigned sum = 0;
            for (unsigned y = 0; y < height && y <= 2; ++y) sum += temp[y * width + x];
            for (unsigned y = 0; y < height; ++y) {
                work[y * width + x] = (sum + 2) / 5;
                if (y >= 2) sum -= temp[(y - 2) * width + x];
                if (y + 3 < height) sum += temp[(y + 3) * width + x];
            }
        }
    }
    for (unsigned y = 0; y < height; ++y) for (unsigned x = 0; x < width; ++x) {
        unsigned soft = work[y * width + x] * 3;
        if (soft > 242) soft = 242;
        if (soft > alpha[y * stride + x]) alpha[y * stride + x] = soft;
    }
    free(work);
    return true;
}
