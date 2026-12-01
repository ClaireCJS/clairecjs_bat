// Terminal frontend. Included here to share the console screen restoration helpers.
#include "scene.hpp"
#include "options.hpp"
namespace {
volatile LONG ansiStopped=0;
BOOL WINAPI ansiControl(DWORD type){
    if(type==CTRL_C_EVENT||type==CTRL_BREAK_EVENT){InterlockedExchange(&ansiStopped,1);return TRUE;}
    return FALSE;
}
struct AnsiSignals {
    AnsiSignals(){InterlockedExchange(&ansiStopped,0);SetConsoleCtrlHandler(nullptr,FALSE);SetConsoleCtrlHandler(ansiControl,TRUE);}
    ~AnsiSignals(){SetConsoleCtrlHandler(ansiControl,FALSE);}
};
struct AnsiField {
    int width=0,height=0,generation=-1;
    float cx=0,cy=0,zoom=0;
    Bytes indices;
    std::vector<float> phases;
    void update(const Scene &s,int w,int h,const Scene::PatternState *old=nullptr){
        auto state=old?*old:s.snapshot();
        if(width==w&&height==h&&generation==state.generation&&cx==s.centerX&&cy==s.centerY&&zoom==s.scale)return;
        width=w;height=h;generation=state.generation;cx=s.centerX;cy=s.centerY;zoom=s.scale;
        indices.resize(size_t(w)*h);phases.resize(size_t(w)*h);
        if(state.pattern>=0){
            srand(state.seed);
            generate_image_continuous_view(state.pattern,indices.data(),w,h,phases.data(),cx,cy,zoom);
        }else{
            for(int y=0;y<h;y++)for(int x=0;x<w;x++){
                int ix=std::clamp(x*320/w,0,319),iy=std::clamp(y*200/h,0,199);
                indices[size_t(y)*w+x]=state.classic[iy*320+ix];
                phases[size_t(y)*w+x]=std::max(0,int(indices[size_t(y)*w+x])-1);
            }
        }
    }
    Color sample(const Scene &s,int x,int y,bool enhanced,const Scene::PatternState *old=nullptr)const{
        const auto &classic=old?old->classic:s.classic;
        const auto &previous=old?old->previous:s.previous;
        const auto &current=old?old->current:s.current;
        if(!enhanced||!s.modern){
            double u=(double(x)/width-s.centerX)/s.scale+.5;
            double v=(double(y)/height-s.centerY)/s.scale+.5;
            if(u<0||u>=1||v<0||v>=1)return {0,0,0,1};
            return current[classic[int(v*200)*320+int(u*320)]];
        }
        float phase=phases[size_t(y)*width+x];
        int index=int(std::floor(phase));
        float spatial=phase-std::floor(phase),temporal=float((old?old->tick:s.tick)/s.interval);
        auto knot=[&](int i){
            int slot=(i%255+255)%255+1;
            auto a=previous[slot],b=current[slot];
            return Color{a.r+(b.r-a.r)*temporal,a.g+(b.g-a.g)*temporal,a.b+(b.b-a.b)*temporal,1};
        };
        auto a=knot(index),b=knot(index+1);
        Color color{a.r+(b.r-a.r)*spatial,a.g+(b.g-a.g)*spatial,a.b+(b.b-a.b)*spatial,1};
        return s.vividPalette && grayPalette(s.paletteState.paletteTypeNum) ? vividGray(color,phase) : color;
    }
};
int ansiByte(float value,float brightness){return std::clamp(int(value*brightness*255+.5f),0,255);}
std::wstring rgbEscape(const Color &c,float brightness,bool background){
    return std::wstring(background?L"\x1b[48;2;":L"\x1b[38;2;")+
        std::to_wstring(ansiByte(c.r,brightness))+L";"+std::to_wstring(ansiByte(c.g,brightness))+L";"+
        std::to_wstring(ansiByte(c.b,brightness))+L"m";
}
WORD ansiNearest(const Color &c,float brightness){
    const int levels[16][3]={{0,0,0},{0,0,128},{0,128,0},{0,128,128},{128,0,0},{128,0,128},
        {128,128,0},{192,192,192},{128,128,128},{0,0,255},{0,255,0},{0,255,255},
        {255,0,0},{255,0,255},{255,255,0},{255,255,255}};
    int r=ansiByte(c.r,brightness),g=ansiByte(c.g,brightness),b=ansiByte(c.b,brightness),best=0,distance=INT_MAX;
    for(int i=0;i<16;i++){
        int dr=r-levels[i][0],dg=g-levels[i][1],db=b-levels[i][2],d=dr*dr+dg*dg+db*db;
        if(d<distance){distance=d;best=i;}
    }
    return WORD(best);
}
void ansiLogo(Screen &s,int x,int y,int scale,WORD color){
    for(wchar_t c:std::wstring(L"ANSIWARP")){
        const char *bits=c==L'N'?"10001110011010110011100011000110001":
                         c==L'S'?"01111100001000001110000010000111110":glyph(c);
        for(int row=0;row<7;row++)for(int col=0;col<5;col++)if(bits[row*5+col]=='1')
            for(int dy=0;dy<scale;dy++)for(int dx=0;dx<scale;dx++)
                s.put(x+col*scale+dx,y+row*scale+dy,L'\x2588',color);
        x+=6*scale;
    }
}
}
int runAnsiWarp(int decade,int nits,double interval,int hold,bool tryFullscreen){
    HANDLE out=GetStdHandle(STD_OUTPUT_HANDLE),in=GetStdHandle(STD_INPUT_HANDLE);
    DWORD mode=0;
    if(!GetConsoleMode(out,&mode)||!GetConsoleMode(in,&mode)){
        writePlain(out,L"ANSIWARP requires an interactive terminal. Run AcidWarp2030.exe --ansi without redirection.\r\n");
        return 2;
    }
    Screen screen(out,in);
    if(screen.buffer==INVALID_HANDLE_VALUE){writePlain(out,L"Could not create ANSiWarp console screen.\r\n");return 2;}
    if(tryFullscreen){
        if(!SetConsoleDisplayMode(screen.buffer,CONSOLE_FULLSCREEN_MODE,nullptr))
            if(HWND window=GetConsoleWindow())ShowWindow(window,SW_SHOWMAXIMIZED);
        screen.resize();
    }
    SetConsoleMode(in,(screen.inputMode|ENABLE_WINDOW_INPUT|ENABLE_MOUSE_INPUT|ENABLE_EXTENDED_FLAGS|ENABLE_PROCESSED_INPUT)&
                        ~(ENABLE_QUICK_EDIT_MODE|ENABLE_VIRTUAL_TERMINAL_INPUT));
    AnsiSignals signals;
    Scene s(decade!=0);s.setDecade(decade);s.nits=nits;s.interval=interval;s.holdSeconds=hold;
    Options settings;
    auto range=[&](const char *key,double fallback,double minimum){try{return DurationRange::parse(settings.get("Animation",key,DurationRange(fallback).text()),minimum);}catch(...){return DurationRange(fallback);}};
    s.holdLength=range("PatternHoldSeconds",hold,1);s.holdSeconds=int(std::lround(s.holdLength.choose(s.rng)));
    s.fadeLength=range("FadeSeconds",3,0);s.crossfadeLength=range("CrossfadeSeconds",0,0);
    AnsiField field,oldField;
    bool confirming=false,scrollWasOn=(GetKeyState(VK_SCROLL)&1)!=0,scrollArmed=!scrollWasOn;
    double started=seconds(),deadline=started,fpsStart=started;
    int frames=0,titleX=0,titleDirection=1;double fps=0,titleStep=started;
    auto feedback=[&](const std::wstring &text){s.feedback=text;s.feedbackUntil=seconds()+2.5;};
    auto era=[&](int d){
        s.setDecade(d);
        feedback(L"Switching to "+std::to_wstring(1990+10*d)+L"s behavior");
    };
    feedback(std::to_wstring(1990+10*s.decade)+L"s mode | ? / F1 keys | Q quit");
    FlushConsoleInputBuffer(in);
    while(!InterlockedCompareExchange(&ansiStopped,0,0)){
        double now=seconds();
        DWORD pending=0;GetNumberOfConsoleInputEvents(in,&pending);
        // Bound input work so a flood of input cannot starve rendering or Ctrl+C.
        for(DWORD i=0;i<std::min<DWORD>(pending,128);i++){
            INPUT_RECORD record{};DWORD count=0;
            if(!ReadConsoleInputW(in,&record,1,&count)){InterlockedExchange(&ansiStopped,1);break;}
            if(record.EventType==MOUSE_EVENT){
                auto &mouse=record.Event.MouseEvent;
                if(s.split&&(mouse.dwButtonState&FROM_LEFT_1ST_BUTTON_PRESSED)){
                    s.divider=std::clamp(float(mouse.dwMousePosition.X)/std::max(1,screen.width-1),0.f,1.f);
                    feedback(L"Original left | Enhanced right - drag divider");
                }
                if(mouse.dwButtonState&RIGHTMOST_BUTTON_PRESSED){s.helpVisible=true;feedback(L"Terminal controls (? / F1 hides)");}
                continue;
            }
            if(record.EventType!=KEY_EVENT)continue;
            auto key=record.Event.KeyEvent;
            if(!key.bKeyDown)continue;
            int vk=key.wVirtualKeyCode;
            bool ctrl=(key.dwControlKeyState&(LEFT_CTRL_PRESSED|RIGHT_CTRL_PRESSED))!=0;
            bool alt=(key.dwControlKeyState&(LEFT_ALT_PRESSED|RIGHT_ALT_PRESSED))!=0;
            bool shift=(key.dwControlKeyState&SHIFT_PRESSED)!=0;
            if(vk==VK_SCROLL){
                bool on=(key.dwControlKeyState&SCROLLLOCK_ON)!=0;
                if(!on)scrollArmed=true;
                s.scrollLocked=scrollArmed&&on;
                feedback(s.scrollLocked?L"Scroll Lock: pattern held":L"Scroll Lock: automatic patterns");continue;
            }
            if(vk==VK_SHIFT||vk==VK_CONTROL||vk==VK_MENU||vk==VK_LWIN||vk==VK_RWIN||
               vk==VK_SNAPSHOT||vk==VK_CAPITAL||vk==VK_NUMLOCK)continue;
            if((ctrl&&vk=='C'&&!alt)||vk==VK_CANCEL){InterlockedExchange(&ansiStopped,1);break;}
            if(confirming){
                if(vk=='Y'||vk==VK_RETURN){InterlockedExchange(&ansiStopped,1);break;}
                if(vk=='N'||vk==VK_ESCAPE){confirming=false;feedback(L"Quit cancelled");}
                continue;
            }
            if(vk=='Q'&&!alt&&!ctrl){confirming=true;continue;}
            if(vk==VK_F1&&(ctrl||alt)){s.setIntervalMs(Scene::defaultIntervalMs);feedback(L"Original DOS palette rate: 18.2 Hz");continue;}
            if(key.uChar.UnicodeChar==L'?'||vk==VK_F1){
                s.helpVisible=!s.helpVisible;feedback(s.helpVisible?L"Keyboard help on":L"Keyboard help off");continue;
            }
            if(ctrl&&alt){
                bool geometry=true;
                switch(vk){
                case VK_LEFT:case VK_NUMPAD4:s.centerX=std::max(-4.f,s.centerX-.025f);break;
                case VK_RIGHT:case VK_NUMPAD6:s.centerX=std::min(5.f,s.centerX+.025f);break;
                case VK_UP:case VK_NUMPAD8:s.centerY=std::max(-4.f,s.centerY-.025f);break;
                case VK_DOWN:case VK_NUMPAD2:s.centerY=std::min(5.f,s.centerY+.025f);break;
                case VK_ADD:case VK_OEM_PLUS:s.scale=std::min(20.f,s.scale*1.1f);break;
                case VK_SUBTRACT:case VK_OEM_MINUS:s.scale=std::max(.05f,s.scale/1.1f);break;
                case VK_HOME:case VK_NUMPAD5:case VK_CLEAR:s.centerX=s.centerY=.5f;s.scale=1;break;
                default:geometry=false;break;
                }
                if(geometry){feedback(L"Warp center "+std::to_wstring(s.centerX)+L", "+std::to_wstring(s.centerY)+L" size "+std::to_wstring(s.scale));continue;}
            }
            if((vk=='C'||vk=='P')&&alt){
                if(ctrl){
                    if(RegSetKeyValueW(HKEY_CURRENT_USER,L"Software\\ClaireCJS\\AcidWarp2030",L"FavoritePalette",
                        REG_BINARY,&s.paletteState,sizeof(WarpPalette))==ERROR_SUCCESS)feedback(L"Favorite palette saved");
                    else feedback(L"Could not save favorite palette");
                }else{
                    WarpPalette favorite{};DWORD size=sizeof(favorite);
                    if(RegGetValueW(HKEY_CURRENT_USER,L"Software\\ClaireCJS\\AcidWarp2030",L"FavoritePalette",
                       RRF_RT_REG_BINARY,nullptr,&favorite,&size)==ERROR_SUCCESS&&size==sizeof(favorite)){
                        s.paletteState=favorite;s.refreshColors();feedback(L"Favorite palette recalled");
                    }else feedback(L"Save a favorite first with Ctrl+Alt+C/P");
                }continue;
            }
            if(alt&&vk=='O'){era((s.decade+1)%5);continue;}
            if(alt&&vk=='N'){
                s.nits=ctrl?(s.nits<600?600:s.nits<1500?1500:s.nits<3000?3000:600):(s.nits==1500?3000:1500);
                feedback(L"Target "+std::to_wstring(s.nits)+L" nits (terminal output stays SDR)");continue;
            }
            if(ctrl&&vk=='T'){
                if(alt){s.split=!s.split;feedback(s.split?L"Original left | Enhanced right - drag divider":L"Comparison off");}
                else feedback(L"Terminal color is SDR; 10-bit/HDR output uses the graphical renderer");
                continue;
            }
            if((alt&&vk==VK_RETURN)||(alt&&vk=='D')||(ctrl&&alt&&vk=='S')){
                feedback(L"Terminal controls its window; wallpaper / multi-monitor / HDR need the graphical renderer");continue;
            }
            if(alt){feedback(L"Shortcut unavailable in terminal mode");continue;}
            switch(vk){
            case 'O':era(s.decade==0?4:0);break;
            case VK_BACK:feedback(s.back()?L"Returning to previous pattern":L"No previous pattern available (or transition active)");break;
            case 'N':case VK_SPACE:s.next();feedback(L"Fading to next pattern");break;
            case 'C':case 'P':s.cyclePalette(shift?-1:1);feedback(L"Palette "+std::to_wstring(s.paletteState.paletteTypeNum+1));break;
            case 'K':warpNewPalette(&s.paletteState);feedback(L"Random palette");break;
            case 'V':s.vividPalette=!s.vividPalette;feedback(s.vividPalette?L"Vivid grayscale palettes on (modern only)":L"Vivid grayscale palettes off");break;
            case 'L':s.locked=!s.locked;feedback(s.locked?L"Pattern held":L"Automatic patterns");break;
            case VK_PAUSE:s.paused=!s.paused;feedback(s.paused?L"Paused":L"Resumed");break;
            case VK_LEFT:s.setIntervalMs(s.intervalMs()+5);feedback(L"Palette step "+std::to_wstring(s.intervalMs())+L" ms");break;
            case VK_RIGHT:s.setIntervalMs(s.intervalMs()-5);feedback(L"Palette step "+std::to_wstring(s.intervalMs())+L" ms");break;
            case VK_NUMPAD5:case VK_CLEAR:case VK_OEM_PLUS:s.setIntervalMs(Scene::defaultIntervalMs);feedback(L"Original DOS palette rate: 18.2 Hz");break;
            case VK_UP:s.setHoldSeconds(std::min(300,s.holdSeconds+5));feedback(L"Pattern duration "+std::to_wstring(s.holdSeconds)+L" seconds");break;
            case VK_DOWN:s.setHoldSeconds(std::max(5,s.holdSeconds-5));feedback(L"Pattern duration "+std::to_wstring(s.holdSeconds)+L" seconds");break;
            case VK_F4:s.infoVisible=!s.infoVisible;feedback(s.infoVisible?L"Pattern information on":L"Pattern information off");break;
            case VK_F5:s.fpsVisible=!s.fpsVisible;feedback(s.fpsVisible?L"FPS on":L"FPS off");break;
            case VK_OEM_4:s.fpsCap=std::max(10,s.fpsCap-10);feedback(L"Frame cap "+std::to_wstring(s.fpsCap)+L" FPS");break;
            case VK_OEM_6:s.fpsCap=std::min(120,s.fpsCap+10);feedback(L"Frame cap "+std::to_wstring(s.fpsCap)+L" FPS");break;
            case VK_ADD:s.enhanced=!s.enhanced;s.split=false;feedback(s.enhanced?L"Enhanced terminal color":L"Original discrete color");break;
            case VK_ESCAPE:s.helpVisible=false;feedback(L"Q to quit (confirmation), Ctrl+C / Ctrl+Break exit immediately");break;
            default:feedback(L"Unassigned terminal key - ? / F1 shows controls");break;
            }
        }
        if(InterlockedCompareExchange(&ansiStopped,0,0))break;
        now=seconds();
        if(now<deadline){Sleep(DWORD(std::clamp((deadline-now)*1000,1.,10.)));continue;}
        deadline=now+1./s.fpsCap;
        s.step(now);
        screen.resize();screen.clear(0);
        int width=screen.width,height=screen.height;
        field.update(s,width,height*2);
        if(s.outgoing&&s.crossfading)oldField.update(s,width,height*2,s.outgoing.get());
        auto terminalColor=[&](int x,int y,bool enhanced){
            auto color=field.sample(s,x,y,enhanced);
            if(s.outgoing&&s.crossfading){
                auto old=oldField.sample(s,x,y,enhanced,s.outgoing.get());float blend=s.crossfadeBlend;
                color={old.r+(color.r-old.r)*blend,old.g+(color.g-old.g)*blend,old.b+(color.b-old.b)*blend,1};
            }
            return color;
        };
        const WORD colors[]={13,9,11,10,14,12};
        int titleScale=std::clamp(std::min(width/55,height/12),1,3);
        int titleY=std::max(2,height/2-4*titleScale);
        int titleRange=std::max(0,width-48*titleScale);
        titleX=std::clamp(titleX,0,titleRange);
        if(titleRange&&now-titleStep>=5./titleRange){
            if(titleX==titleRange)titleDirection=-1;
            else if(titleX==0)titleDirection=1;
            titleX+=titleDirection;titleStep=now;
        }
        if(!s.helpVisible&&!s.infoVisible&&height>=12&&width>=48)
            ansiLogo(screen,titleX,titleY,titleScale,colors[int(now*3)%6]);
        screen.text(2,1,L"ANSIWARP  |  "+std::to_wstring(1990+10*s.decade)+L"s mode",15);
        if(now<s.feedbackUntil)screen.text(2,0,s.feedback,14);
        screen.text(2,height-1,L"?/F1 keys  |  Q quit  |  Ctrl+C / Ctrl+Break exit",11);
        if(s.infoVisible){
            screen.text(2,3,L"Pattern "+std::to_wstring(s.pattern)+L"  Palette "+std::to_wstring(s.paletteState.paletteTypeNum+1),15);
            screen.text(2,4,L"Palette: "+std::to_wstring(1/s.interval)+L" Hz | Hold: "+std::to_wstring(s.holdSeconds)+L"s",15);
            screen.text(2,5,L"Terminal: "+std::to_wstring(width)+L"x"+std::to_wstring(height)+L" cells | SDR "+(screen.vt?L"24-bit VT":L"16-color fallback"),15);
        }
        if(s.infoVisible)screen.text(2,6,L"Target "+std::to_wstring(s.nits)+L" nits (SDR terminal) | Enhanced "+(s.enhanced?L"on":L"off")+L" | Split "+(s.split?L"on":L"off"),15);
        if(s.helpVisible){
            const wchar_t *keys=
                L"ANSIWARP KEYS (F1 / ? hides)\n"
                L"Space/N: next pattern | Backspace: previous | O: earliest/latest | Alt+O: next decade\n"
                L"C / P: next palette | Shift+C/P: previous | K: random | V: vivid gray (modern)\n"
                L"Alt+C/P: favorite | Ctrl+Alt+C/P: save favorite\n"
                L"Right / Left: faster / slower | = / keypad 5 / modified F1: reset speed\n"
                L"Up / Down: longer / shorter pattern duration | L / ScrollLock: hold\n"
                L"Pause: pause / resume | [ / ]: frame cap | F4: information | F5: FPS\n"
                L"Ctrl+Alt+arrows/keypad: move center | Ctrl+Alt +/-: grow / shrink\n"
                L"Ctrl+Alt+Home / keypad 5: restore center and size\n"
                L"NumPad+: original/enhanced | Ctrl+Alt+T: split | left-drag: divider\n"
                L"Alt+N: 1500/3000 | Ctrl+Alt+N: 600/1500/3000 (SDR terminal unchanged)\n"
                L"Q: quit with Y/Enter confirmation; N/Esc cancels | Ctrl+C/Break: exit\n"
                L"Terminal owns fullscreen and colors; HDR, wallpaper, tray and layouts use GUI.\n"
                L"Terminal settings are temporary; saving a favorite is explicit.";
            auto lines=wrap(keys,width);
            int y=3;for(auto &line:lines)if(y<height-2)screen.text(2,y++,line.text,15);
        }
        if(confirming){
            std::wstring prompt=L"Quit ANSiWarp?  Y / Enter: quit   N / Esc: continue";
            auto lines=wrap(prompt.c_str(),width);
            int y=std::max(0,height/2);
            for(auto &line:lines)if(y<height)screen.text(2,y++,line.text,14);
        }
        frames++;
        if(now-fpsStart>=.5){fps=frames/(now-fpsStart);frames=0;fpsStart=now;}
        if(s.fpsVisible){
            auto text=std::to_wstring(int(std::lround(fps)))+L" FPS / "+std::to_wstring(s.fpsCap);
            screen.text(std::max(0,width-int(text.size())-1),0,text,11);
        }
        if(!screen.vt){
            for(int y=0;y<height;y++)for(int x=0;x<width;x++){
                auto &cell=screen.pixels[size_t(y)*width+x];
                if(cell.Attributes!=0)continue;
                bool enhanced=s.split?float(x)/width>=s.divider:s.enhanced;
                auto top=terminalColor(x,y*2,enhanced),bottom=terminalColor(x,y*2+1,enhanced);
                cell.Char.UnicodeChar=L'\x2580';
                cell.Attributes=ansiNearest(top,s.brightness)|(ansiNearest(bottom,s.brightness)<<4);
            }
            screen.present();
        }else{
            std::wstring frame;frame.reserve(size_t(width)*height*55);
            for(int y=0;y<height;y++){
                frame+=L"\x1b["+std::to_wstring(y+1)+L";1H";
                for(int x=0;x<width;x++){
                    auto &cell=screen.pixels[size_t(y)*width+x];
                    if(cell.Attributes!=0){
                        bool italic=(y==1&&x>=2&&x<6)||(y>=titleY&&y<titleY+7*titleScale&&x>=titleX&&x<titleX+24*titleScale&&!s.helpVisible&&!s.infoVisible);
                        frame+=italic?L"\x1b[3m":L"\x1b[23m";
                        Color text{float((cell.Attributes&4)?1:.25),float((cell.Attributes&2)?1:.25),float((cell.Attributes&1)?1:.25),1};
                        frame+=rgbEscape(text,1,false);frame+=L"\x1b[48;2;0;0;0m";frame+=cell.Char.UnicodeChar;
                    }else{
                        bool enhanced=s.split?float(x)/width>=s.divider:s.enhanced;
                        auto top=terminalColor(x,y*2,enhanced),bottom=terminalColor(x,y*2+1,enhanced);
                        frame+=L"\x1b[23m";frame+=rgbEscape(top,s.brightness,false);frame+=rgbEscape(bottom,s.brightness,true);
                        frame+=s.split&&x==int(s.divider*(width-1))?L'\x2502':L'\x2580';
                    }
                }
            }
            frame+=L"\x1b[0m";
            // Disable wrapping to keep the bottom-right cell from scrolling the viewport.
            DWORD outputMode=0;GetConsoleMode(screen.buffer,&outputMode);
            SetConsoleMode(screen.buffer,outputMode&~ENABLE_WRAP_AT_EOL_OUTPUT);
            writePlain(screen.buffer,frame);
        }
    }
    return 0;
}
