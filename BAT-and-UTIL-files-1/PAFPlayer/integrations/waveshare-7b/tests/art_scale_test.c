#include "art_scale.h"
#include <assert.h>
#include <stdio.h>
static void check(unsigned width, unsigned height, unsigned stride)
{
    uint16_t pixels[100];
    const uint16_t original[] = {0xf800, 0x07e0, 0x001f, 0xffff, 0x8410, 0};
    for (unsigned i = 0; i < 100; ++i) pixels[i] = i < 6 ? original[i] : 0xdead;
    assert(art_scale_expand_565(pixels, 2, 3, width, height, stride));
    for (unsigned y = 0; y < height; ++y) for (unsigned x = 0; x < width; ++x)
        assert(pixels[y * stride + x] == original[y * 3 / height * 2 + x * 2 / width]);
    assert(pixels[height * stride] == 0xdead);
}
int main(void)
{
    check(4, 6, 4); check(3, 5, 4); check(2, 3, 4); check(2, 9, 2);
    uint16_t pixel = 1;
    assert(!art_scale_expand_565(&pixel, 2, 3, 1, 3, 2));
    puts("PASS: in-place expansion, RGB565 colors, odd widths and padded rows");
}
