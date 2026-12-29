#include "alpha_scale.h"
#include <assert.h>
#include <stdio.h>
#include <string.h>
int main(void)
{
    uint8_t source[9 * 12] = {0}, out[10000];
    source[3 * 12 + 4] = 255; source[3 * 12 + 5] = 128; source[4 * 12 + 4] = 64;
    alpha_box_t b = alpha_scaled_box(source,9,9,12,-4,-3,256);
    unsigned stride = (b.width+3)&~3u;
    memset(out,0,sizeof(out));
    alpha_scale_into(source,9,9,12,-4,-3,256,b,out,stride);
    for (unsigned y=0;y<b.height;++y) for(unsigned x=0;x<b.width;++x) {
        const int sx=b.x+(int)x+4,sy=b.y+(int)y+3;
        assert(out[y*stride+x] == (sx>=0&&sx<9&&sy>=0&&sy<9 ? source[sy*12+sx] : 0));
    }
    b=alpha_scaled_box(source,9,9,12,-4,-3,640);stride=(b.width+3)&~3u;
    alpha_scale_into(source,9,9,12,-4,-3,640,b,out,stride);
    unsigned total=0;
    for(unsigned y=0;y<b.height;++y) for(unsigned x=0;x<b.width;++x) total+=out[y*stride+x];
    assert(total>2000 && total<4000);
    memset(source,0,sizeof(source));
    assert(!alpha_bounds(source,9,9,12,&b));
    puts("PASS: identity alpha, negative origins, smooth scaling and transparent margins");
}
