#include "alpha_scale.h"
#include <stddef.h>
static int floor_div(int64_t n, int d)
{
    return n >= 0 ? n / d : -((-n + d - 1) / d);
}
bool alpha_bounds(const uint8_t *p, unsigned width, unsigned height, unsigned stride, alpha_box_t *box)
{
    unsigned left = width, right = 0, top = height, bottom = 0;
    for (unsigned y = 0; y < height; ++y) for (unsigned x = 0; x < width; ++x) {
        if (!p[y * stride + x]) continue;
        if (x < left) left = x;
        if (x > right) right = x;
        if (y < top) top = y;
        if (y > bottom) bottom = y;
    }
    if (left == width) { *box = (alpha_box_t){0, 0, 1, 1}; return false; }
    *box = (alpha_box_t){left, top, right - left + 1, bottom - top + 1};
    return true;
}
alpha_box_t alpha_scaled_box(const uint8_t *p, unsigned width, unsigned height, unsigned stride,
                              int ox, int oy, unsigned scale)
{
    alpha_box_t b;
    if (!scale || !alpha_bounds(p, width, height, stride, &b)) return (alpha_box_t){0, 0, 1, 1};
    /* Keep a transparent sample around the ink for bilinear edge filtering. */
    const int x1 = floor_div((int64_t)(b.x + ox - 1) * scale, 256) - 1;
    const int y1 = floor_div((int64_t)(b.y + oy - 1) * scale, 256) - 1;
    const int x2 = -floor_div(-(int64_t)(b.x + (int)b.width + ox + 1) * scale, 256) + 1;
    const int y2 = -floor_div(-(int64_t)(b.y + (int)b.height + oy + 1) * scale, 256) + 1;
    return (alpha_box_t){x1, y1, x2 - x1, y2 - y1};
}
static unsigned sample(const uint8_t *p, unsigned width, unsigned height, unsigned stride, int x, int y)
{
    return x < 0 || y < 0 || x >= (int)width || y >= (int)height ? 0 : p[y * stride + x];
}
void alpha_scale_into(const uint8_t *p, unsigned width, unsigned height, unsigned stride,
                       int ox, int oy, unsigned scale, alpha_box_t b, uint8_t *out, unsigned out_stride)
{
    if (!scale) return;
    int x_positions[b.width];
    for (unsigned x = 0; x < b.width; ++x)
        x_positions[x] = floor_div(((int64_t)(b.x + (int)x) * 256 + 128) * 256, scale) - 128 - ox * 256;
    for (unsigned y = 0; y < b.height; ++y) {
        const int sy = floor_div(((int64_t)(b.y + (int)y) * 256 + 128) * 256, scale) - 128 - oy * 256;
        const int iy = floor_div(sy, 256), fy = sy - iy * 256;
        for (unsigned x = 0; x < b.width; ++x) {
            const int sx = x_positions[x];
            const int ix = floor_div(sx, 256), fx = sx - ix * 256;
            const unsigned upper = sample(p,width,height,stride,ix,iy)*(256-fx) + sample(p,width,height,stride,ix+1,iy)*fx;
            const unsigned lower = sample(p,width,height,stride,ix,iy+1)*(256-fx) + sample(p,width,height,stride,ix+1,iy+1)*fx;
            out[y * out_stride + x] = (upper*(256-fy) + lower*fy + 32768) >> 16;
        }
        for (unsigned x = b.width; x < out_stride; ++x) out[y * out_stride + x] = 0;
    }
}
