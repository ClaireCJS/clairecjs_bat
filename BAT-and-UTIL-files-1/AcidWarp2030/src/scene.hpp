#pragma once
#include <algorithm>
#include <array>
#include <chrono>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <random>
#include <string>
#include <vector>
#include <memory>
#include "duration.hpp"
extern "C"
{
    void generate_image(int, unsigned char *, int, int, int, int, int, int);
    void generate_image_float(int, unsigned char *, int, int, int, int, int, int, int);
    void generate_image_continuous(int, unsigned char *, int, int, int, int, int, int, int, float *);
    void generate_image_continuous_view(int,unsigned char*,int,int,float*,double,double,double);
#include "upstream/rolnfade.h"
    void writeBitmapImageToArray(unsigned char *, int, int, int, int);
}
using Bytes = std::vector<unsigned char>;
inline double seconds()
{
    using namespace std::chrono;
    return duration<double>(steady_clock::now().time_since_epoch()).count();
}
struct Color
{
    float r, g, b, a;
};
// Optional modern tint for the original grayscale palette families.
inline bool grayPalette(int id){return id==1||id==2||id==5||id==6;}
inline Color vividGray(Color gray,float slot){
    constexpr float tau=6.283185307f, third=2.094395102f;
    float phase=tau*slot/255.f, value=(gray.r+gray.g+gray.b)/3.f;
    auto tint=[&](float offset){return .26f+.74f*(.5f+.5f*std::cos(phase+offset));};
    return {value*tint(0),value*tint(-third),value*tint(third),gray.a};
}
struct Scene
{
    struct PatternState {
        int pattern,generation;unsigned seed;Bytes classic;WarpPalette paletteState;
        std::array<Color,256> previous,current;double tick;
    };
    PatternState snapshot()const{return {pattern,generation,seed,classic,paletteState,previous,current,tick};}
    std::vector<PatternState> history;
    std::shared_ptr<PatternState> outgoing;
    DurationRange fadeLength{3},crossfadeLength{0},holdLength{20};
    double transitionLength=3;
    float crossfadeBlend=1;
    bool crossfading=false,goingBack=false;
    void restorePattern(const PatternState &state);
    bool back();
    void beginTransition(bool previousPattern=false,double now=seconds());
    void setHoldSeconds(int value){holdSeconds=value;holdLength=DurationRange(value);}
    WarpPalette paletteState{};
    std::array<int, 40> bag{};
    std::mt19937 rng{std::random_device{}()};
    int pos = 40, pattern = 0, generation = 0;
    unsigned seed = 0;
    int holdSeconds = 20, fpsCap = 120, decade = 4, nits = 3000;
    bool enhanced = true, vividPalette = false, gradientTest = false, quantizeComparison = false;
    bool tenBit = true, split = false;
    float divider = .5f;
    float centerX=.5f,centerY=.5f,scale=1.f;
    void setDecade(int value) { decade = std::clamp(value,0,4); modern = decade != 0; fpsCap = decade < 2 ? 30 : decade < 4 ? 60 : 120; messageUntil = seconds()+1.7; }
    bool helpVisible = false, fpsVisible = false, infoVisible = false;
    std::wstring feedback;
    double feedbackUntil = 0;
    void cyclePalette(int direction);
    void refreshColors();
    bool modern = true, paused = false, locked = false, scrollLocked = false, autoFade = false;
    static constexpr int defaultIntervalMs = 55;
    static constexpr double originalInterval = 65536.0 / 1193180.0;
    uint64_t paletteSteps = 0;
    double interval = originalInterval, tick = 0, age = 0, last = seconds(), transition = -1, messageUntil = 0;
    bool switched = false;
    float brightness = 1;
    Bytes classic = Bytes(320 * 200);
    std::array<Color, 256> previous{}, current{};
    explicit Scene(bool startModern);
    void advance(bool remember=true);
    void startWallpaperPalette();
    void step(double now);
    int intervalMs() const { return static_cast<int>(std::lround(interval * 1000)); }
    void setIntervalMs(int ms)
    {
        const double updated = ms == defaultIntervalMs ? originalInterval : std::clamp(ms, 5, 1000) / 1000.0;
        tick *= updated / interval;
        interval = updated;
    }
    void next(){if(transition<0)beginTransition();}
    size_t previousCount()const{return history.size();}
    void era(bool value)
    {
        if (value != modern)
        {
            modern = value;
            messageUntil = seconds() + 1.7;
        }
    }
};
