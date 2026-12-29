#include "art_scale.h"
#ifdef ESP_PLATFORM
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#endif
bool art_scale_expand_565(uint16_t *pixels, unsigned sw, unsigned sh,
                          unsigned width, unsigned height, unsigned stride)
{
    if (!pixels || !sw || !sh || width < sw || height < sh || stride < width) return false;
    /* Walking backward preserves every source pixel until its last use, even
       when destination rows have padding. No second image buffer is needed. */
    for (unsigned y = height; y-- > 0;) {
        const unsigned source_row = y * sh / height * sw;
        for (unsigned x = width; x-- > 0;)
            pixels[y * stride + x] = pixels[source_row + x * sw / width];
#ifdef ESP_PLATFORM
        if (!(y % 32)) vTaskDelay(1);
#endif
    }
    return true;
}
