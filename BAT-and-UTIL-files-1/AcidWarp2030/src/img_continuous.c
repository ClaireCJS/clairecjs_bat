/* Reuse every upstream floating-point pattern with fractional output retained. */
#if defined(_MSC_VER)
#define THREAD_LOCAL __declspec(thread)
#else
#define THREAD_LOCAL _Thread_local
#endif
static THREAD_LOCAL double viewPanX=0,viewPanY=0,viewScale=1;
#define ENABLE_CONTINUOUS
#include "upstream/img_float.c"
void generate_image_continuous_view(int pattern, unsigned char *bytes, int width, int height,
                                    float *phases, double centerX, double centerY, double scale)
{
    viewPanX=centerX-.5;viewPanY=centerY-.5;viewScale=scale;
    generate_image_continuous(pattern,bytes,width/2,height/2,width,height,256,width,1,phases);
    viewPanX=viewPanY=0;viewScale=1;
}
