#include "scene.hpp"
extern "C"
{
    int abort_draw = 0;
}
static std::array<Color, 256> palette;
extern "C" void disp_setPalette(unsigned char *p)
{
    for (auto &c : palette)
    {
        c = {p[0] * (4.f / 255), p[1] * (4.f / 255), p[2] * (4.f / 255), 1};
        p += 3;
    }
}
Scene::Scene(bool startModern) : modern(startModern)
{
    setDecade(startModern ? 4 : 0);
    for (int i = 0; i < 40; ++i)
        bag[i] = i;
    if (modern)
        advance();
    else
    {
        pattern = -1;
        generation = 1;
        seed = rng();
        srand(seed);
        writeBitmapImageToArray(classic.data(), 0, 320, 200, 320);
    }
    warpInitRolNFade(&paletteState, 1);
    previous = current = palette;
}
extern "C" void initPalArray(unsigned char *, int);
void Scene::refreshColors()
{
    warpApplyPalette(&paletteState);
    previous = current = palette;
}
void Scene::cyclePalette(int direction)
{
    int index = (paletteState.paletteTypeNum + direction + 8) % 8;
    paletteState.paletteTypeNum = index;
    initPalArray(paletteState.main, index);
    std::copy_n(paletteState.main, sizeof(paletteState.main), paletteState.target);
    paletteState.FadeCompleteFlag = 1;
    refreshColors();
}
void Scene::startWallpaperPalette()
{
    warpNewPalette(&paletteState);
    std::copy_n(paletteState.target, sizeof(paletteState.main), paletteState.main);
    warpApplyPalette(&paletteState);
    previous = current = palette;
}

void Scene::restorePattern(const PatternState &state){
    pattern=state.pattern;seed=state.seed;classic=state.classic;paletteState=state.paletteState;
    previous=state.previous;current=state.current;tick=state.tick;
    ++generation;age=0;holdSeconds=int(std::lround(holdLength.choose(rng)));autoFade=false;
}
bool Scene::back(){
    if(transition>=0||history.empty())return false;
    beginTransition(true);return true;
}
void Scene::beginTransition(bool previousPattern,double now){
    if(previousPattern&&history.empty())return;
    goingBack=previousPattern;switched=false;autoFade=false;transition=now;
    double cross=crossfadeLength.choose(rng);
    crossfading=cross>0;crossfadeBlend=crossfading?0.f:1.f;
    transitionLength=crossfading?cross:fadeLength.choose(rng);
    outgoing=std::make_shared<PatternState>(snapshot());
    if(crossfading||transitionLength==0){
        if(goingBack){auto state=std::move(history.back());history.pop_back();restorePattern(state);}
        else advance();
        switched=true;
        // Avoid an additional upstream palette fade darkening a crossfade.
        if(!goingBack){std::copy_n(paletteState.target,sizeof(paletteState.main),paletteState.main);paletteState.FadeCompleteFlag=1;refreshColors();}
        if(transitionLength==0){transition=-1;crossfadeBlend=1;outgoing.reset();}
    }
}
void Scene::advance(bool remember)
{
    if(remember&&generation>0){
        history.push_back(outgoing?*outgoing:snapshot());
        if(history.size()>64)history.erase(history.begin());
    }
    if (pos == 40)
    {
        std::shuffle(bag.begin(), bag.end(), rng);
        pos = 0;
    }
    pattern = bag[pos++];
    seed = rng();
    ++generation;
    age = 0;
    holdSeconds=int(std::lround(holdLength.choose(rng)));
    autoFade = false;
    srand(seed);
    generate_image(pattern, classic.data(), 160, 100, 320, 200, 256, 320);
    warpNewPalette(&paletteState);
}
void Scene::step(double now)
{
    double dt = std::max(0., now - last);
    last = now;
    if (transition >= 0)
    {
        double progress=transitionLength>0?std::clamp((now-transition)/transitionLength,0.,1.):1;
        if(crossfading){crossfadeBlend=float(progress);brightness=1;}
        else {
            if(progress>=.5&&!switched){
                if(goingBack){auto state=std::move(history.back());history.pop_back();restorePattern(state);}
                else advance();
                if(!goingBack){std::copy_n(paletteState.target,sizeof(paletteState.main),paletteState.main);paletteState.FadeCompleteFlag=1;refreshColors();}
                switched=true;
            }
            brightness=float(std::abs(progress*2-1));
        }
        if(progress>=1){transition=-1;brightness=1;crossfadeBlend=1;outgoing.reset();}
    }
    if (paused)
        return;
    if (scrollLocked && autoFade)
    {
        autoFade = false;
        warpNewPalette(&paletteState);
    }
    tick += dt;
    while (tick + 1e-10 >= interval)
    {
        tick = std::max(0., tick - interval);
        ++paletteSteps;
        age += interval;
        previous = current;
        warpFadeInAndRotate(&paletteState);
        current = palette;
        if (!locked && !scrollLocked && !autoFade && transition < 0 && age >= holdSeconds)
        {
            beginTransition(false,now);
        }
    }
}
