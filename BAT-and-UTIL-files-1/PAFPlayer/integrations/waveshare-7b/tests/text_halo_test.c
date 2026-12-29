#include "text_halo.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void)
{
    unsigned char mask[50 * 104];
    memset(mask, 0, sizeof(mask));
    for (unsigned y = 15; y < 35; ++y) for (unsigned x = 18; x < 23; ++x)
        mask[y * 104 + x] = mask[y * 104 + x + 60] = 255;
    assert(text_halo_apply(mask, 100, 50, 104));
    assert(mask[25 * 104 + 20] == 255);
    assert(mask[25 * 104 + 25] > 0);
    assert(mask[25 * 104 + 25] > mask[25 * 104 + 27]);
    assert(mask[25 * 104 + 40] == 0); /* Artwork between words remains clear. */
    assert(mask[0] == 0 && mask[49 * 104 + 99] == 0);
    for (unsigned y = 0; y < 50; ++y) for (unsigned x = 100; x < 104; ++x)
        assert(mask[y * 104 + x] == 0); /* Stride padding is untouched. */
    assert(!text_halo_apply(mask, 100, 50, 99));
    puts("PASS: dense core, graded halo, transparent gaps, preserved stride");
}
