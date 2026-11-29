// Compare the same elapsed animation time at several presentation cadences.
#include "../src/scene.hpp"
#include <iostream>
#include <stdexcept>
struct Result {uint64_t steps;double phase;std::array<Color,256> colors;};
Result simulate(int fps){
    Scene scene(true);scene.last=0;scene.locked=true;
    scene.paletteState={};warpInitRolNFade(&scene.paletteState,1);scene.refreshColors();srand(12345);
    for(int frame=1;frame<=fps*12;frame++)scene.step(double(frame)/fps);
    return {scene.paletteSteps,scene.tick/scene.interval,scene.current};
}

void check(bool value,const char *message){if(!value)throw std::runtime_error(message);}
void transitionTests(){
    Scene s(true);s.locked=true;s.last=0;
    auto first=s.snapshot();
    s.beginTransition(false,1);
    s.step(1);check(s.brightness==1&&s.pattern==first.pattern,"Fade start changed pattern");
    s.step(1.75);check(std::abs(s.brightness-.5f)<1e-6,"Fade did not use configured duration");
    s.step(2.5);check(s.brightness==0&&s.previousCount()==1,"Fade midpoint/history failed");
    s.step(4);check(s.transition<0&&s.brightness==1,"Fade did not end at three seconds");
    s.beginTransition(true,5);s.step(6.5);
    check(s.pattern==first.pattern&&s.seed==first.seed&&s.classic==first.classic,"Backspace did not restore exact pattern");
    s.step(8);check(!s.back(),"Empty history should be a no-op");
    s.fadeLength=DurationRange::parse("10-30");
    for(int i=0;i<30;i++){
        s.beginTransition(false,10+i*40);
        check(s.transitionLength>=10&&s.transitionLength<=30,"Random fade outside range");
        s.step(10+i*40+s.transitionLength);
    }
    s.crossfadeLength=DurationRange(4);s.beginTransition(false,1300);
    check(s.crossfading&&s.outgoing&&s.crossfadeBlend==0,"Crossfade did not retain source");
    s.step(1302);check(std::abs(s.crossfadeBlend-.5f)<1e-6&&s.brightness==1,"Crossfade midpoint failed");
    s.step(1304);check(s.transition<0&&!s.outgoing&&s.crossfadeBlend==1,"Crossfade did not release source");
    s.crossfadeLength=DurationRange(0);s.fadeLength=DurationRange(0);
    int generation=s.generation;s.beginTransition(false,1400);
    check(s.generation==generation+1&&s.transition<0,"Zero fade failed");
    s.locked=false;s.holdSeconds=1;s.age=0;s.last=1500;
    s.fadeLength=DurationRange(2);s.step(1501.1);
    check(s.transition>=0,"Automatic advance did not use transition engine");
    for(auto bad:{"30-10","-1","nan","inf","1-2-3","1e3","","3601","1x"}){
        bool rejected=false;try{DurationRange::parse(bad);}catch(...){rejected=true;}
        check(rejected,"Invalid duration accepted");
    }
    check(DurationRange::parse(" 10 - 30 ").text()=="10-30","Range normalization failed");
    std::cout<<"PASS: pattern history/seed restoration, fixed/random/zero fades, crossfade, automatic timing and input validation\n";
}

int main(){
    transitionTests();
    auto baseline=simulate(30);
    for(int fps:{60,120,144}){
        auto other=simulate(fps);
        if(other.steps!=baseline.steps||std::abs(other.phase-baseline.phase)>1e-7||
           memcmp(other.colors.data(),baseline.colors.data(),sizeof(other.colors)))
            throw std::runtime_error("Animation depends on frame rate");
    }
    std::cout<<"PASS: identical palette and interpolation phase after 12 seconds at 30, 60, 120 and 144 fps; "
             <<baseline.steps<<" updates, original rate "<<1/Scene::originalInterval<<" Hz\n";
}
