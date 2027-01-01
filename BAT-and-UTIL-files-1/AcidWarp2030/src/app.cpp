#include "render.hpp"
#include "options.hpp"
#include "console_help.hpp"
#include "readme_sync.hpp"
#include "hdr_visual.hpp"
#include <iomanip>
#include <map>
#include <set>
#include <iostream>
#include <mmsystem.h>
#include <shellapi.h>
#include <stdexcept>
#include <string>
#include <utility>
#pragma comment(lib, "d3d11")
#pragma comment(lib, "dxgi")
#pragma comment(lib, "d3dcompiler")
#pragma comment(lib, "user32")
#pragma comment(lib, "gdi32")
#pragma comment(lib, "shell32")
#pragma comment(lib, "advapi32")
#pragma comment(lib, "winmm")
using std::wstring;
const wchar_t *controlClass = L"Claire.AcidWarp2030.Controller.1";
const wchar_t *viewClass = L"Claire.AcidWarp2030.View.1";
const wchar_t *settings = L"Software\\ClaireCJS\\AcidWarp2030";
const wchar_t *title = L"AcidWarp 2030";
enum Place
{
    Window,
    Full,
    Wall
};
enum Action
{
    Classic = 1,
    Modern,
    Windowed,
    Fullscreen,
    Wallpaper,
    Pause,
    Next,
    Quit,
    Resume,
    Faster,
    Slower,
    ResetSpeed,
    LongerHold,
    ShorterHold, CycleDecade, ToggleTen, CompareTen, KeyHelp, PatternInfo, FpsHud, LowerCap, RaiseCap, ForwardPalette, BackPalette, Favorite, SaveFavorite, ToggleEnhanced, CompareEnhanced, Gradient,
    DifferentScreens, SameScreens, SpanScreens, WarpLeft, WarpRight, WarpUp, WarpDown, WarpGrow, WarpShrink, WarpReset, SavePaletteSpeed, SavePatternDuration, SaveSpanCenter, ToggleMultiFullscreen, PreviousPattern, TransitionSettings,
    Nits600, Nits1500, Nits3000, Cap30, Cap60, Cap120, Cap144, Cap165, Cap240, Cap360, Cap500,
    Era1990, Era2000, Era2010, Era2020, Era2030, ToggleVivid, LaunchAnsi, ToggleStartup, LaunchHdrTest
};
struct View
{
    HWND hwnd;
    HMONITOR mon;
    std::unique_ptr<Render> gfx;
    Scene *animation = nullptr;
};
struct Request
{
    int era = -1, place = -1, defaultEra = -1, defaultFull = -1, action = 0, nits = -1, defaultNits = -1;
    bool status = false, help = false, ansi = false, ansiFullscreen = false, hdrTest = false;
    std::wstring readyEvent;
    bool defaultsOnly() const
    {
        return (defaultEra >= 0 || defaultFull >= 0 || defaultNits >= 0) && place < 0 && era < 0 && nits < 0 && !action && !status;
    }
};
static const wchar_t *help = LR"(AcidWarp 2030 1.18.3

COMMAND LINE
  AcidWarp2030.exe --mode 1990s|2000s|2010s|2020s|2030s
  --ansi                        ANSiWarp: interactive terminal-only AcidWarp
  --hdr-test                    HDR nits comparison, waits for Space
  HDR test: P next, Shift+P/Backspace previous, C/Shift+C palettes, S compare, 1/2/3 targets, Space keys, Q finish
  Tray / surface menu: Launch ANSiWarp in a new fullscreen terminal
  --windowed / --fullscreen / --wallpaper
  --switch-to-fullscreen
  --nits 1500                    Request HDR peak; output maps to display-reported limit
  Alt+N: 1500/3000 nits; Ctrl+Alt+N: 600/1500/3000 nits; shows monitor max
  --set-default-nits 1500        Save the startup HDR peak
  --set-default-mode 2030s       Save the startup decade
  --set-default-fullscreen on|off
  --status                      Query the running copy and exit
  --next / --pause / --resume / --quit
  --help / --? / help / ?        Open this help
  Explicit options override saved defaults. Last option in each group wins.
  Defaults-only commands save settings without opening the visualizer.

DISPLAY AND COLOR
  Alt+Enter      Windowed / fullscreen
  Alt+D          Wallpaper on every monitor
  O / Alt+O      Earliest/latest decade / next decade
  NumPad+        Original / enhanced color
  V              Vivid grayscale palettes (modern only; experimental)
  Ctrl+T         Toggle output precision
  Ctrl+Alt+T     Original left / enhanced right; drag the divider
  F4 / F5        Preset, resolution, bit depth and HDR / measured FPS
  [ / ]          Lower / raise frame cap by 10 FPS (higher than 120 by choice)
  Right-click    Open decade, nits, ANSiWarp and other controls
  Tray Settings   Start with Windows (opt in for this account)

PATTERNS AND PALETTES
  Space / N      Fade to the next pattern (configured transition length)
  Backspace      Return to the previous pattern
  Settings menu  Pattern hold, fade length, and experimental crossfade; values or ranges
  C / P          Next palette; Shift reverses
  Ctrl+Alt+C/P   Save favorite palette; Alt+C/P recalls it
  K              Random palette
  Right / Left   Faster / slower palette animation
  = / NumPad5    Reset to the original DOS palette rate (about 18.2 Hz)
  Ctrl+F1 / Alt+F1 / Ctrl+Alt+F1 also reset palette speed
  Up / Down      Longer / shorter pattern duration
  L / ScrollLock Hold the pattern; ScrollLock already on at startup is ignored
  Pause/Break    Pause / resume
  Palette speed and pattern duration are temporary until saved from the menu.

MONITORS AND GEOMETRY
  Ctrl+Alt+S     Open the monitor layout menu
  Ctrl+Alt+arrows Move the center, including keypad arrows
  Ctrl+Alt +/-  Grow / shrink, including keypad keys
  Ctrl+Alt+Home / Ctrl+Alt+NumPad5 Restore center and scale
  Spanning centers save only from the menu, separately for each monitor setup.
  Fullscreen uses all monitors only when the Multi-monitor checkbox is on.
  Wallpaper always uses all monitors.

OTHER
  ? / F1         On-screen keyboard summary
  Escape         Leave fullscreen
  Q              Quit
  Options live in AcidWarp2030.ini beside the EXE.
  HDR output uses Windows HDR/scRGB or HDR10. HDR10+ metadata is not generated.
)";
int eraValue(wstring s)
{
    if (s == L"1990s")
        return 0;
    if (s == L"2000s") return 2;
    if (s == L"2010s") return 3;
    if (s == L"2020s") return 4;
    if (s == L"2030s") return 1;
    throw std::runtime_error("Expected 1990s or 2030s");
}
Request parse(const wchar_t *line)
{
    int n;
    auto argv = CommandLineToArgvW(line, &n);
    if (!argv)
        throw std::runtime_error("Cannot parse command");
    std::unique_ptr<void, decltype(&LocalFree)> owner(argv, LocalFree);
    Request r;
    for (int i = 1; i < n; ++i)
    {
        wstring s = argv[i];
        auto value = [&]() -> wstring {
            if (++i >= n)
                throw std::runtime_error("Missing option value");
            return argv[i];
        };
        if (s == L"--nits" || s == L"--set-default-nits" || s == L"--set-nits")
        {
            auto v=value(); size_t end=0; int n=std::stoi(v,&end);
            if(end!=v.size() || n<80 || n>10000) throw std::runtime_error("Nits must be 80 to 10000");
            if(s==L"--nits") r.nits=n; else r.defaultNits=n;
        }
        else if(s==L"--ansi") r.ansi=true;
        else if(s==L"--hdr-test") r.hdrTest=true;
        else if(s==L"--internal-ansi-fullscreen") r.ansiFullscreen=true;
        else if(s==L"--internal-worker") r.readyEvent=value();
        else if (s == L"--mode")
            r.era = eraValue(value());
        else if (s == L"--set-default-mode")
            r.defaultEra = eraValue(value());
        else if (s == L"--set-default-fullscreen")
        {
            auto v = value();
            if (v != L"on" && v != L"off")
                throw std::runtime_error("Expected on or off");
            r.defaultFull = v == L"on";
        }
        else if (s == L"--windowed")
            r.place = Window;
        else if (s == L"--fullscreen" || s == L"--switch-to-fullscreen")
            r.place = Full;
        else if (s == L"--wallpaper")
            r.place = Wall;
        else if (s == L"--pause")
            r.action = Pause;
        else if (s == L"--resume")
            r.action = Resume;
        else if (s == L"--quit")
            r.action = Quit;
        else if (s == L"--next")
            r.action = Next;
        else if (s == L"--status")
            r.status = true;
        else if (s == L"--help" || s == L"-h" || s == L"--?" || s == L"help" || s == L"?")
            r.help = true;
        else
            { r.help = true; break; }
    }
    if((r.ansiFullscreen&&!r.ansi)||
       (r.ansi&&(r.status||r.action||r.place>=0||r.defaultEra>=0||r.defaultFull>=0||r.defaultNits>=0||!r.readyEvent.empty())))
        throw std::runtime_error("--ansi accepts --mode and --nits; run GUI control/default commands separately");
    return r;
}
Options &options(){static Options ini;return ini;}
void save(const wchar_t *name, int value)
{
    if (value < 0)
        return;
    std::string key,valueText;
    if(wcscmp(name,L"Modern")==0){key="StartupMode";valueText=std::to_string(value==0?1990:value==1?2030:1990+(value-1)*10)+"s";}
    else if(wcscmp(name,L"Fullscreen")==0){key="Fullscreen";valueText=value?"on":"off";}
    else {key="PeakNits";valueText=std::to_string(value);}
    options().update({{"Display",key,valueText}});
}
int readValue(const wchar_t *name, int fallback)
{
    DWORD v=0,size=sizeof(v);
    int legacy=RegGetValueW(HKEY_CURRENT_USER,settings,name,RRF_RT_REG_DWORD,nullptr,&v,&size)==ERROR_SUCCESS ? int(v) : fallback;
    if(wcscmp(name,L"Modern")==0){
        std::string stored=options().get("Display","StartupMode","");
        if(stored.empty())return legacy;
        try{return eraValue(wstring(stored.begin(),stored.end()));}catch(...){return legacy;}
    }
    return int(options().number("Display","PeakNits",legacy,80,10000));
}
bool read(const wchar_t *name, bool fallback)
{
    DWORD v=0,size=sizeof(v);
    bool legacy=RegGetValueW(HKEY_CURRENT_USER,settings,name,RRF_RT_REG_DWORD,nullptr,&v,&size)==ERROR_SUCCESS?v!=0:fallback;
    return options().get("Display","Fullscreen",legacy?"on":"off")=="on";
}
void output(wstring msg, bool error = false, bool quietWithoutConsole = false)
{
    HANDLE dest = GetStdHandle(error ? STD_ERROR_HANDLE : STD_OUTPUT_HANDLE);
    if (!dest || dest == INVALID_HANDLE_VALUE)
    {
        if (AttachConsole(ATTACH_PARENT_PROCESS))
            dest = GetStdHandle(error ? STD_ERROR_HANDLE : STD_OUTPUT_HANDLE);
    }
    if (dest && dest != INVALID_HANDLE_VALUE)
    {
        msg += L"\r\n";
        DWORD done;
        if (WriteConsoleW(dest, msg.data(), DWORD(msg.size()), &done, nullptr))
            return;
        int len = WideCharToMultiByte(CP_UTF8, 0, msg.data(), int(msg.size()), nullptr, 0, nullptr, nullptr);
        std::string bytes(len, 0);
        WideCharToMultiByte(CP_UTF8, 0, msg.data(), int(msg.size()), bytes.data(), len, nullptr, nullptr);
        if (WriteFile(dest, bytes.data(), len, &done, nullptr))
            return;
    }
    // A GUI launch can have no writable console, or inherit an invalid output
    // handle. Status queries must always terminate without a modal dialog.
    if (!quietWithoutConsole)
        MessageBoxW(nullptr, msg.c_str(), title, error ? MB_ICONERROR : MB_OK);
}
wstring wide(const char *s)
{
    return wstring(s, s + strlen(s));
}
static HWND control, mainWin;
static std::unique_ptr<Scene> scene;
static std::vector<View> views;
static std::map<wstring, std::unique_ptr<Scene>> wallpapers;
static Place place = Window, returnPlace = Window;
static WINDOWPLACEMENT saved{sizeof(saved)};
static bool dirty = false, running = true;
static double refreshAt = 0;
static UINT taskbarMsg;
static NOTIFYICONDATAW tray{};
static wstring reply;
#include "transition_settings.inl"
enum Layout {Different,Same,Span};
static Layout layout=Different;
static bool multiFullscreen=false;
static const char *layoutNames[]={"Different","Same","Span"};
static std::string spanProfile;
std::pair<std::string,std::string> monitorSignature(){
    std::vector<std::wstring> monitors;
    EnumDisplayMonitors(nullptr,nullptr,[](HMONITOR m,HDC,LPRECT,LPARAM p)->BOOL{
        MONITORINFOEXW info{};info.cbSize=sizeof(info);GetMonitorInfoW(m,&info);
        RECT r=info.rcMonitor;
        DISPLAY_DEVICEW device{};device.cb=sizeof(device);
        std::wstring identity=info.szDevice;
        if(EnumDisplayDevicesW(info.szDevice,0,&device,EDD_GET_DEVICE_INTERFACE_NAME) && device.DeviceID[0])
            identity+=L" "+std::wstring(device.DeviceID);
        std::wstring text=identity+L" ("+std::to_wstring(r.left)+L","+std::to_wstring(r.top)+L","+std::to_wstring(r.right-r.left)+L"x"+std::to_wstring(r.bottom-r.top)+L")";
        ((std::vector<std::wstring>*)p)->push_back(text);return TRUE;
    },(LPARAM)&monitors);
    std::sort(monitors.begin(),monitors.end());std::string signature;
    for(const auto &s:monitors){for(wchar_t c:s)signature.push_back(char(c));signature+="; ";}
    uint64_t hash=14695981039346656037ull;
    for(unsigned char c:signature){hash^=c;hash*=1099511628211ull;}
    std::ostringstream key;key<<"WarpSpan."<<std::hex<<hash;
    return {key.str(),signature};
}
void loadGeometry(){
    auto setup=monitorSignature();
    const std::string section=layout==Span?setup.first:"Warp";
    spanProfile=layout==Span?setup.first:"";
    scene->centerX=float(options().number(section.c_str(),"CenterX",.5,-4,5));
    scene->centerY=float(options().number(section.c_str(),"CenterY",.5,-4,5));
    scene->scale=float(options().number(section.c_str(),"Scale",1,.05,20));
}
void persistGeometry(){
    std::vector<IniChange> changes={{"MultiMonitor","Layout",layoutNames[layout]},
                                   {"MultiMonitor","Fullscreen",multiFullscreen?"on":"off"}};
    if(layout==Span){
        auto setup=monitorSignature();
        changes.push_back({setup.first,"MonitorArrangement",setup.second});
        changes.push_back({setup.first,"Scale",std::to_string(scene->scale)});
    }else{
        changes.push_back({"Warp","CenterX",std::to_string(scene->centerX)});
        changes.push_back({"Warp","CenterY",std::to_string(scene->centerY)});
        changes.push_back({"Warp","Scale",std::to_string(scene->scale)});
    }
    options().update(changes);
}
static bool scrollLocked = false;
void addTray()
{
    tray.cbSize = sizeof(tray);
    tray.hWnd = control;
    tray.uID = 1;
    tray.uFlags = NIF_MESSAGE | NIF_ICON | NIF_TIP;
    tray.uCallbackMessage = WM_APP + 1;
    tray.hIcon = LoadIconW(nullptr, IDI_APPLICATION);
    wcscpy_s(tray.szTip, L"AcidWarp 2030");
    Shell_NotifyIconW(NIM_ADD, &tray);
}
void releaseViews()
{
    for (auto &v : views)
    {
        if (v.gfx)
        {
            v.gfx->ctx->ClearState();
            v.gfx->ctx->Flush();
            v.gfx.reset();
        }
        if (v.hwnd != mainWin && IsWindow(v.hwnd))
            DestroyWindow(v.hwnd);
    }
    views.clear();
}
struct ShellHost
{
    HWND parent = nullptr, icons = nullptr;
};
ShellHost shellHost()
{
    HWND prog = FindWindowW(L"Progman", nullptr);
    if (!prog)
        return {};
    DWORD_PTR ignored;
    SendMessageTimeoutW(prog, 0x052c, 0xd, 1, SMTO_ABORTIFHUNG, 500, &ignored);
    HWND icons = FindWindowExW(prog, nullptr, L"SHELLDLL_DefView", nullptr);
    if (icons && FindWindowExW(prog, nullptr, L"WorkerW", nullptr))
        return {prog, icons};
    ShellHost h;
    EnumWindows(
        [](HWND w, LPARAM p) -> BOOL {
            if (FindWindowExW(w, nullptr, L"SHELLDLL_DefView", nullptr))
            {
                auto host = FindWindowExW(nullptr, w, L"WorkerW", nullptr);
                if (host)
                {
                    ((ShellHost *)p)->parent = host;
                    return FALSE;
                }
            }
            return TRUE;
        },
        (LPARAM)&h);
    return h;
}
void makeViews()
{
    releaseViews();dirty=false;
    if(layout==Span && monitorSignature().first!=spanProfile)loadGeometry();
    if(place==Window || (place==Full&&!multiFullscreen)){
        HMONITOR mon=MonitorFromWindow(mainWin,MONITOR_DEFAULTTONEAREST);
        views.push_back({mainWin,mon,std::make_unique<Render>(mainWin,mon,scene->decade,scene->tenBit),scene.get()});
        wallpapers.clear();return;
    }
    ShellHost host;
    if(place==Wall){host=shellHost();if(!host.parent)throw std::runtime_error("Explorer wallpaper host unavailable");}
    std::vector<HMONITOR> monitors;
    EnumDisplayMonitors(nullptr,nullptr,[](HMONITOR m,HDC,LPRECT,LPARAM p)->BOOL{
        ((std::vector<HMONITOR>*)p)->push_back(m);return TRUE;
    },(LPARAM)&monitors);
    RECT canvas{GetSystemMetrics(SM_XVIRTUALSCREEN),GetSystemMetrics(SM_YVIRTUALSCREEN),0,0};
    canvas.right=canvas.left+GetSystemMetrics(SM_CXVIRTUALSCREEN);
    canvas.bottom=canvas.top+GetSystemMetrics(SM_CYVIRTUALSCREEN);
    HMONITOR primaryView=MonitorFromWindow(mainWin,MONITOR_DEFAULTTONEAREST);
    std::set<wstring> connected;
    for(auto mon:monitors){
        MONITORINFO mi{sizeof(mi)};GetMonitorInfoW(mon,&mi);RECT r=mi.rcMonitor;POINT p{r.left,r.top};
        HWND w;
        if(place==Full&&mon==primaryView)w=mainWin;
        else{
            if(place==Wall)ScreenToClient(host.parent,&p);
            w=CreateWindowExW(WS_EX_TOOLWINDOW|(place==Wall?WS_EX_NOACTIVATE:0),viewClass,
                place==Wall?L"AcidWarp wallpaper":L"AcidWarp fullscreen",
                place==Wall?WS_CHILD|WS_CLIPSIBLINGS:WS_POPUP,
                p.x,p.y,r.right-r.left,r.bottom-r.top,host.parent,nullptr,GetModuleHandleW(nullptr),nullptr);
            if(!w)throw std::runtime_error("Could not create monitor view");
            SetWindowPos(w,place==Wall&&host.icons?host.icons:HWND_TOP,0,0,0,0,SWP_NOSIZE|SWP_NOMOVE|SWP_NOACTIVATE|SWP_SHOWWINDOW);
        }
        views.push_back({w,mon,{}});
        auto &view=views.back();view.gfx=std::make_unique<Render>(w,mon,scene->decade,scene->tenBit);
        const auto &name=view.gfx->monitor;connected.insert(name);
        if(layout==Different){
            auto &animation=wallpapers[name];
            if(!animation){
                animation=std::make_unique<Scene>(true);
                std::set<int> used;
                for(const auto &entry:wallpapers)if(entry.second&&entry.second.get()!=animation.get())used.insert(entry.second->pattern);
                while(used.size()<animation->bag.size()&&used.count(animation->pattern))animation->advance();
                animation->history.clear();
                animation->setDecade(scene->decade);animation->startWallpaperPalette();
            }
            view.animation=animation.get();
        }else view.animation=scene.get();
        if(layout==Span){
            auto &g=*view.gfx;
            g.canvasWidth=canvas.right-canvas.left;g.canvasHeight=canvas.bottom-canvas.top;
            g.canvasX=r.left-canvas.left;g.canvasY=r.top-canvas.top;
        }
    }
    for(auto it=wallpapers.begin();it!=wallpapers.end();)
        if(layout!=Different||!connected.count(it->first))it=wallpapers.erase(it);else ++it;
}
void requestRebuild()
{
    dirty = true;
    refreshAt = seconds() + .12;
}
void changePlace(Place target)
{
    if (target == place)
        return;
    scene->last=seconds();
    if (place == Window)
        GetWindowPlacement(mainWin, &saved);
    if (target == Wall)
        returnPlace = place;
    place = target;
    if (place == Wall)
        ShowWindow(mainWin, SW_HIDE);
    else if (place == Full)
    {
        MONITORINFO mi{sizeof(mi)};
        GetMonitorInfoW(MonitorFromWindow(mainWin, MONITOR_DEFAULTTONEAREST), &mi);
        RECT r = mi.rcMonitor;
        SetWindowLongPtrW(mainWin, GWL_STYLE, WS_POPUP | WS_VISIBLE);
        SetWindowPos(mainWin, HWND_TOP, r.left, r.top, r.right - r.left, r.bottom - r.top,
                     SWP_FRAMECHANGED | SWP_SHOWWINDOW);
    }
    else
    {
        SetWindowLongPtrW(mainWin, GWL_STYLE, WS_OVERLAPPEDWINDOW | WS_VISIBLE);
        SetWindowPlacement(mainWin, &saved);
        SetWindowPos(mainWin, nullptr, 0, 0, 0, 0,
                     SWP_NOMOVE | SWP_NOSIZE | SWP_NOZORDER | SWP_FRAMECHANGED | SWP_SHOWWINDOW);
    }
    makeViews();
    if (place != Wall)
        SetForegroundWindow(mainWin);
}
int monitorCount();
// Launch a separate terminal session without disturbing the GUI singleton.
bool launchAnsiWarp(){
    wchar_t path[32768]{};
    DWORD length=GetModuleFileNameW(nullptr,path,32768);
    if(!length||length>=32768)throw std::runtime_error("Could not locate AcidWarp2030.exe");
    std::wstring exe(path),directory=exe.substr(0,exe.find_last_of(L"\\/"));
    std::wstring era=std::to_wstring(1990+10*scene->decade)+L"s";
    auto start=[&](const wchar_t *application,std::wstring command,DWORD flags,WORD show){
        STARTUPINFOW startup{};startup.cb=sizeof(startup);
        startup.dwFlags=STARTF_USESHOWWINDOW;startup.wShowWindow=show;
        PROCESS_INFORMATION process{};
        if(!CreateProcessW(application,command.data(),nullptr,nullptr,FALSE,flags,nullptr,directory.c_str(),&startup,&process))
            return false;
        CloseHandle(process.hThread);CloseHandle(process.hProcess);
        return true;
    };
    wchar_t terminal[32768]{};
    DWORD found=SearchPathW(nullptr,L"wt.exe",nullptr,32768,terminal,nullptr);
    if(found&&found<32768){
        std::wstring wt(terminal);
        std::wstring line=L"\""+wt+L"\" -w new -F nt --title \"ANSiWarp\" -d \""+directory+
            L"\" \""+exe+L"\" --ansi --mode "+era;
        if(start(wt.c_str(),line,0,SW_SHOW))return true;
    }
    std::wstring line=L"\""+exe+L"\" --ansi --mode "+era+L" --internal-ansi-fullscreen";
    if(!start(exe.c_str(),line,CREATE_NEW_CONSOLE,SW_SHOWMAXIMIZED))
        throw std::runtime_error("Could not launch a separate ANSiWarp console: "+std::to_string(GetLastError()));
    return false;
}
const wchar_t *startupRunKey=L"Software\\Microsoft\\Windows\\CurrentVersion\\Run";
const wchar_t *startupRunValue=L"Claire.AcidWarp2030";
bool startWithWindows(){
    DWORD size=0;
    LSTATUS result=RegGetValueW(HKEY_CURRENT_USER,startupRunKey,startupRunValue,RRF_RT_ANY,nullptr,nullptr,&size);
    if(result==ERROR_FILE_NOT_FOUND||result==ERROR_PATH_NOT_FOUND)return false;
    if(result!=ERROR_SUCCESS&&result!=ERROR_MORE_DATA)
        throw std::runtime_error("Could not read Windows startup setting: "+std::to_string(result));
    return true;
}
void setStartWithWindows(bool enabled){
    HKEY key=nullptr;
    LSTATUS result=enabled?
        RegCreateKeyExW(HKEY_CURRENT_USER,startupRunKey,0,nullptr,REG_OPTION_NON_VOLATILE,KEY_SET_VALUE,nullptr,&key,nullptr):
        RegOpenKeyExW(HKEY_CURRENT_USER,startupRunKey,0,KEY_SET_VALUE,&key);
    if(!enabled&&(result==ERROR_FILE_NOT_FOUND||result==ERROR_PATH_NOT_FOUND))return;
    if(result!=ERROR_SUCCESS)throw std::runtime_error("Could not open Windows startup setting: "+std::to_string(result));
    if(enabled){
        wchar_t path[32768]{};DWORD length=GetModuleFileNameW(nullptr,path,32768);
        if(!length||length>=32768){RegCloseKey(key);throw std::runtime_error("Could not locate AcidWarp2030.exe for Windows startup");}
        std::wstring command=L"\""+std::wstring(path,length)+L"\"";
        if(command.size()>260){RegCloseKey(key);throw std::runtime_error("Windows startup command exceeds 260 characters");}
        result=RegSetValueExW(key,startupRunValue,0,REG_SZ,
            reinterpret_cast<const BYTE*>(command.c_str()),DWORD((command.size()+1)*sizeof(wchar_t)));
    }else result=RegDeleteValueW(key,startupRunValue);
    RegCloseKey(key);
    if(!enabled&&result==ERROR_FILE_NOT_FOUND)return;
    if(result!=ERROR_SUCCESS)throw std::runtime_error("Could not change Windows startup setting: "+std::to_string(result));
}
void action(int id)
{
    switch (id)
    {
    case DifferentScreens:case SameScreens:case SpanScreens:
        if(monitorCount()<2)break;
        layout=Layout(id-DifferentScreens);loadGeometry();persistGeometry();makeViews();break;
    case TransitionSettings:showTransitionSettings();break;
    case LaunchHdrTest: {
        wchar_t exe[32768]{};
        DWORD count = GetModuleFileNameW(nullptr, exe, 32768);
        if (!count || count >= 32768) throw std::runtime_error("Could not locate the HDR comparison executable");
        std::wstring command = L"\"" + std::wstring(exe) + L"\" --hdr-test";
        STARTUPINFOW startup{sizeof(startup)};
        PROCESS_INFORMATION process{};
        if (!CreateProcessW(exe, command.data(), nullptr, nullptr, FALSE, CREATE_NO_WINDOW,
                            nullptr, nullptr, &startup, &process))
            throw std::runtime_error("Could not start the HDR nits comparison");
        CloseHandle(process.hThread);
        CloseHandle(process.hProcess);
        break;
    }
    case LaunchAnsi:launchAnsiWarp();break;
    case ToggleStartup:setStartWithWindows(!startWithWindows());break;
    case SavePatternDuration:
        options().update({{"Animation","PatternHoldSeconds",scene->holdLength.text()}});break;
    case SaveSpanCenter:{
        if(layout!=Span)break;
        auto setup=monitorSignature();
        options().update({{setup.first,"MonitorArrangement",setup.second},{setup.first,"CenterX",std::to_string(scene->centerX)},{setup.first,"CenterY",std::to_string(scene->centerY)}});break;
    }
    case ToggleMultiFullscreen:multiFullscreen=!multiFullscreen;persistGeometry();if(place==Full)makeViews();break;
    case WarpLeft: scene->centerX=std::max(-4.f,scene->centerX-.025f);persistGeometry();break;
    case WarpRight: scene->centerX=std::min(5.f,scene->centerX+.025f);persistGeometry();break;
    case WarpUp: scene->centerY=std::max(-4.f,scene->centerY-.025f);persistGeometry();break;
    case WarpDown: scene->centerY=std::min(5.f,scene->centerY+.025f);persistGeometry();break;
    case WarpGrow: scene->scale=std::min(20.f,scene->scale*1.1f);persistGeometry();break;
    case WarpShrink: scene->scale=std::max(.05f,scene->scale/1.1f);persistGeometry();break;
    case WarpReset: scene->centerX=scene->centerY=.5f;scene->scale=1;persistGeometry();break;
    case Classic:
    case Modern:
        if (scene->decade != (id == Modern ? 4 : 0))
        {
            scene->setDecade(id == Modern ? 4 : 0);
            requestRebuild();
        }
        break;
    case Windowed:
    case Fullscreen:
    case Wallpaper: {
        const Place before = place;
        try
        {
            changePlace(Place(id - Windowed));
        }
        catch (...)
        {
            if (place != before)
                changePlace(before);
            throw;
        }
        break;
    }
    case CycleDecade: scene->setDecade((scene->decade+1)%5); requestRebuild(); break;
    case Era1990: case Era2000: case Era2010: case Era2020: case Era2030:
        scene->setDecade(id-Era1990);requestRebuild();break;
    case Nits600:case Nits1500:case Nits3000:
        scene->nits=id==Nits600?600:id==Nits1500?1500:3000;break;
    case Cap30:case Cap60:case Cap120:case Cap144:case Cap165:case Cap240:case Cap360:case Cap500:{
        static const int caps[]={30,60,120,144,165,240,360,500};
        scene->fpsCap=caps[id-Cap30];break;
    }
    case ToggleTen: scene->tenBit=!scene->tenBit; scene->split=false; requestRebuild(); break;
    case CompareTen: scene->split=!scene->split; scene->quantizeComparison=true; break;
    case ToggleEnhanced: scene->enhanced=!scene->enhanced; scene->split=false; break;
    case CompareEnhanced: scene->split=!scene->split; scene->quantizeComparison=false; break;
    case Gradient: scene->gradientTest=!scene->gradientTest; break;
    case ToggleVivid: scene->vividPalette=!scene->vividPalette; break;
    case Pause:
        scene->paused = true;
        break;
    case Resume:
        scene->paused = false;
        break;
    case KeyHelp: scene->helpVisible=!scene->helpVisible; break;
    case PatternInfo: scene->infoVisible=!scene->infoVisible; break;
    case FpsHud: scene->fpsVisible=!scene->fpsVisible; break;
    case LowerCap: scene->fpsCap=std::max(10,scene->fpsCap-10); break;
    case RaiseCap: scene->fpsCap=std::min(1000,scene->fpsCap+10); break;
    case SaveFavorite:{
        const Scene &source=place==Wall && !views.empty() && views.front().animation ? *views.front().animation : *scene;
        if(RegSetKeyValueW(HKEY_CURRENT_USER,settings,L"FavoritePalette",REG_BINARY,&source.paletteState,sizeof(WarpPalette))!=ERROR_SUCCESS)
            throw std::runtime_error("Unable to save favorite palette");
        break;
    }
    case Favorite: case ForwardPalette: case BackPalette:{
        WarpPalette favorite{}; DWORD size=sizeof(favorite);
        if(id==Favorite && (RegGetValueW(HKEY_CURRENT_USER,settings,L"FavoritePalette",RRF_RT_REG_BINARY,nullptr,&favorite,&size)!=ERROR_SUCCESS || size!=sizeof(favorite))){
            MessageBoxW(place==Wall?control:mainWin,L"Save a favorite with Ctrl+Alt+C or the tray menu first.",title,MB_OK);break;
        }
        auto applyPaletteChange=[&](Scene &s){
            if(id==Favorite){s.paletteState=favorite;s.refreshColors();}
            else s.cyclePalette(id==ForwardPalette?1:-1);
        };
        if(layout==Different && !wallpapers.empty()){for(auto &entry:wallpapers)if(entry.second)applyPaletteChange(*entry.second);}
        else applyPaletteChange(*scene);
        break;
    }
    case PreviousPattern:{
        bool restored=false;
        if(layout==Different&&!wallpapers.empty()){
            for(auto &entry:wallpapers)if(entry.second)restored=entry.second->back()||restored;
        }else restored=scene->back();
        scene->feedback=restored?L"Returning to previous pattern":L"No previous pattern available (or transition is active)";
        scene->feedbackUntil=seconds()+2.5;
        break;
    }
    case Next:
        if (layout==Different && !wallpapers.empty())
        {
            for (auto &entry : wallpapers)
                if (entry.second) entry.second->next();
        }
        else scene->next();
        break;
    case Faster:
        scene->setIntervalMs(scene->intervalMs() - 5);
        break;
    case Slower:
        scene->setIntervalMs(scene->intervalMs() + 5);
        break;
    case LongerHold:
        scene->setHoldSeconds(std::min(300, scene->holdSeconds + 5));
        break;
    case ShorterHold:
        scene->setHoldSeconds(std::max(5, scene->holdSeconds - 5));
        break;
    case SavePaletteSpeed:
        options().update({{"Animation","PaletteStepMilliseconds",std::to_string(scene->interval*1000)}});
        break;
    case ResetSpeed:
        scene->setIntervalMs(Scene::defaultIntervalMs);
        break;
    case Quit:
        EndMenu();
        running = false;
        break;
    }
    const Scene &active = place==Wall && !views.empty() && views.front().animation ? *views.front().animation : *scene;
    std::wstring message;
    switch(id) {
    case Classic: case Modern: message=scene->modern?L"Switching to 2030s behavior":L"Switching to 1990s behavior"; break;
    case Windowed: message=L"Windowed"; break; case Fullscreen: message=L"Fullscreen"; break; case Wallpaper: message=L"Desktop wallpaper"; break;
    case Pause: message=L"Paused"; break; case Resume: message=L"Resumed"; break;
    case LaunchAnsi:message=L"Launching ANSiWarp";break;
    case LaunchHdrTest:message=L"HDR comparison waiting for Space";break;
    case ToggleStartup:message=startWithWindows()?L"Start with Windows enabled for this account":L"Start with Windows disabled";break;
    case CycleDecade:case Era1990:case Era2000:case Era2010:case Era2020:case Era2030:
        message=std::to_wstring(1990+10*scene->decade)+L"s mode"; break;
    case Nits600:case Nits1500:case Nits3000:message=L"HDR peak target: "+std::to_wstring(scene->nits)+L" nits";break;
    case Cap30:case Cap60:case Cap120:case Cap144:case Cap165:case Cap240:case Cap360:case Cap500:
        message=L"Frame cap: "+std::to_wstring(scene->fpsCap)+L" FPS";break;
    case ToggleTen: message=scene->tenBit?L"10-bit output requested":L"8-bit output requested"; break;
    case SavePatternDuration:message=L"Default pattern duration saved";break;
    case SaveSpanCenter:message=L"Spanning center saved for this monitor arrangement";break;
    case ToggleMultiFullscreen:message=multiFullscreen?L"Fullscreen uses all monitors":L"Fullscreen uses current monitor";break;
    case DifferentScreens:message=L"Different warps on each screen";break;
    case SameScreens:message=L"Same warp on all screens";break;
    case SpanScreens:message=L"One warp across all screens";break;
    case WarpLeft:case WarpRight:case WarpUp:case WarpDown:case WarpGrow:case WarpShrink:case WarpReset:
        message=L"Warp center "+std::to_wstring(scene->centerX)+L", "+std::to_wstring(scene->centerY)+L" scale "+std::to_wstring(scene->scale);break;
    case ToggleEnhanced: message=scene->enhanced?L"Enhanced color on":L"Original color on"; break;
    case CompareEnhanced: message=scene->split?L"Original left | Enhanced right - drag divider":L"Comparison off"; break;
    case Gradient: message=scene->gradientTest?L"Smooth gradient test on":L"Pattern display restored"; break;
    case ToggleVivid: message=scene->vividPalette?L"Vivid grayscale palettes on (modern only)":L"Vivid grayscale palettes off";break;
    case CompareTen: message=scene->split?L"Comparison on: simulated 8-bit | output":L"Comparison off"; break;
    case KeyHelp: message=scene->helpVisible?L"Keyboard help on":L"Keyboard help off"; break;
    case PatternInfo: message=scene->infoVisible?L"Pattern and palette on":L"Pattern and palette off"; break;
    case FpsHud: message=scene->fpsVisible?L"FPS display on":L"FPS display off"; break;
    case LowerCap: case RaiseCap: message=L"Frame cap: "+std::to_wstring(scene->fpsCap)+L" FPS"; break;
    case SavePaletteSpeed: message=L"Default palette speed saved: "+std::to_wstring(1/scene->interval)+L" updates/sec";break;
    case Faster: case Slower: case ResetSpeed: message=L"Palette step: "+std::to_wstring(scene->intervalMs())+L" ms"; break;
    case LongerHold: case ShorterHold: message=L"Pattern duration: "+std::to_wstring(scene->holdSeconds)+L" seconds"; break;
    case Next: message=L"Fading to next pattern"; break;
    case ForwardPalette: case BackPalette: message=L"Palette "+std::to_wstring(active.paletteState.paletteTypeNum+1); break;
    case Favorite: message=L"Favorite palette recalled"; break; case SaveFavorite: message=L"Favorite palette saved"; break;
    }
    if(!message.empty()) { scene->feedback=message; scene->feedbackUntil=seconds()+2.5; }
}
wstring status()
{
    const Scene &visible = place == Wall && !views.empty() && views.front().animation ? *views.front().animation : *scene;
    std::wostringstream s;
    s << (std::to_wstring(1990+10*scene->decade)+L"s") << L" "
      << (place == Full   ? L"fullscreen"
          : place == Wall ? L"wallpaper"
                          : L"windowed")
      << L" pattern=" << visible.pattern << L" generation=" << visible.generation << L" paused=" << scene->paused
      << L" fading=" << (visible.transition >= 0) << L" overlay=" << (visible.messageUntil > seconds());
    s << L" layout=" << layoutNames[layout] << L" fullscreen_all_monitors=" << multiFullscreen << L" center_profile=" << (layout==Span?spanProfile.c_str():"Warp") << L" center_x=" << scene->centerX << L" center_y=" << scene->centerY << L" scale=" << scene->scale << L" palette_hz=" << 1/scene->interval << L" palette_steps=" << visible.paletteSteps;
    s << L" scroll_lock_hold=" << scrollLocked;
    s << L" fps_cap=" << scene->fpsCap << L" help=" << scene->helpVisible << L" fps_hud=" << scene->fpsVisible << L" info=" << scene->infoVisible << L" feedback=" << (seconds()<scene->feedbackUntil) << L" palette=" << visible.paletteState.paletteTypeNum;
    s << L" enhanced=" << scene->enhanced << L" vivid_gray=" << scene->vividPalette << L" gradient=" << scene->gradientTest << L" nits=" << scene->nits << L" swap_bits=" << (views.empty()?0:views.front().gfx->fp16?16:views.front().gfx->tenOutput?10:8) << L" hdr10plus=0" << L" split=" << scene->split << L" divider=" << scene->divider << L" palette_step_ms=" << scene->intervalMs() << L" pattern_hold_s=" << scene->holdSeconds << L" history=" << visible.previousCount() << L" fade_seconds=" << scene->fadeLength.text().c_str() << L" crossfade_seconds=" << scene->crossfadeLength.text().c_str() << L" transition_length=" << visible.transitionLength << L" crossfade_blend=" << visible.crossfadeBlend;
    for (auto &v : views)
    {
        auto &g = *v.gfx;
        RECT r{};
        GetWindowRect(v.hwnd, &r);
        s << L"\n"
          << g.monitor << L" " << g.width << L"x" << g.height << L" at " << r.left << L"," << r.top << L" "
          << (g.hdr ? (g.fp16 ? L"HDR scRGB FP16" : L"HDR10 PQ/BT.2020") : g.fp16 ? L"scRGB FP16 SDR" : g.tenOutput ? L"10-bit SDR" : L"8-bit SDR") << L" target=" << std::min(g.rate,double(scene->fpsCap)) << L"Hz field=" << g.fieldWidth << L"x" << g.fieldHeight << L" reference_white=" << g.paperWhite << L"nits reported_peak=" << g.reportedPeak << L"nits mapped_peak=" << g.mappedPeak(scene->nits) << L"nits canvas=" << g.canvasWidth << L"x" << g.canvasHeight << L" offset=" << g.canvasX << L"," << g.canvasY << L" presented=";
        if (g.displayFps > 0)
            s << std::fixed << std::setprecision(1) << g.displayFps << L"fps";
        else
            s << L"unavailable";
        if (v.animation)
            s << L" pattern=" << v.animation->pattern << L" generation=" << v.animation->generation << L" seed=" << v.animation->seed;
    }
    return s.str();
}
wstring apply(const Request &r)
{
    save(L"Modern", r.defaultEra);
    save(L"Fullscreen", r.defaultFull);
    save(L"PeakNits", r.defaultNits);
    if(r.nits>=0){scene->nits=r.nits;scene->feedback=L"HDR peak target: "+std::to_wstring(scene->nits)+L" nits";scene->feedbackUntil=seconds()+2.5;}
    if (r.era >= 0) { scene->setDecade(r.era==1?4:r.era==0?0:r.era-1); requestRebuild(); }
    if (r.place >= 0)
        action(Windowed + r.place);
    if (r.action)
        action(r.action);
    if (r.status)
        return status();
    if (r.defaultNits >= 0) return L"Default HDR peak brightness set to " + std::to_wstring(r.defaultNits) + L" nits.";
    if (r.era < 0 && r.place < 0 && !r.action && !r.defaultsOnly() && place != Wall)
    {
        if (IsIconic(mainWin))
            ShowWindow(mainWin, SW_RESTORE);
        SetForegroundWindow(mainWin);
    }
    return L"OK";
}
int monitorCount(){return GetSystemMetrics(SM_CMONITORS);}
void layoutItems(HMENU m){
    const wchar_t *labels[]={L"Different warps on each screen",L"Same warp on all screens",L"One warp across all screens"};
    for(int i=0;i<3;i++)AppendMenuW(m,MF_STRING|(layout==i?MF_CHECKED:0)|(monitorCount()<2?MF_GRAYED:0),DifferentScreens+i,labels[i]);
}
void layoutMenu(){
    HMENU m=CreatePopupMenu();layoutItems(m);POINT p;GetCursorPos(&p);SetForegroundWindow(control);
    TrackPopupMenu(m,TPM_RIGHTBUTTON,p.x,p.y,0,control,nullptr);
    DestroyMenu(m);PostMessageW(control,WM_NULL,0,0);
}
void menu()
{
    HMENU root=CreatePopupMenu();
    auto submenu=[&](const wchar_t *name) {
        HMENU m=CreatePopupMenu(); AppendMenuW(root,MF_POPUP,(UINT_PTR)m,name); return m;
    };
    auto item=[](HMENU m,int id,const wchar_t *name,bool checked=false) {
        AppendMenuW(m,MF_STRING|(checked?MF_CHECKED:0),id,name);
    };
    HMENU multi=CreatePopupMenu();layoutItems(multi);
    AppendMenuW(root,MF_POPUP|(monitorCount()<2?MF_GRAYED:0),(UINT_PTR)multi,L"Multi-monitor");
    item(multi,ToggleMultiFullscreen,L"Use this layout on all monitors in fullscreen",multiFullscreen);
    HMENU warp=submenu(L"Warp center and size");
    AppendMenuW(warp,MF_STRING|(layout==Span?0:MF_GRAYED),SaveSpanCenter,L"Save spanning center for this monitor arrangement");
    item(warp,WarpLeft,L"Move left");item(warp,WarpRight,L"Move right");item(warp,WarpUp,L"Move up");item(warp,WarpDown,L"Move down");
    item(warp,WarpGrow,L"Grow warp");item(warp,WarpShrink,L"Shrink warp");item(warp,WarpReset,L"Restore original center and size");
    HMENU display=submenu(L"Display");
    item(display,Windowed,place==Wall?L"Return to windowed":L"Windowed",place==Window);
    item(display,Fullscreen,L"Fullscreen",place==Full);
    item(display,Wallpaper,L"Desktop wallpaper",place==Wall);
    item(display,CycleDecade,L"Next decade (Alt+O)");
    HMENU eras=CreatePopupMenu();AppendMenuW(display,MF_POPUP,(UINT_PTR)eras,L"Decade");
    for(int i=0;i<5;i++){
        auto name=std::to_wstring(1990+i*10)+L"s";
        item(eras,Era1990+i,name.c_str(),scene->decade==i);
    }
    HMENU peaks=CreatePopupMenu();AppendMenuW(display,MF_POPUP,(UINT_PTR)peaks,L"HDR peak target (session)");
    item(peaks,Nits600,L"600 nits",scene->nits==600);
    item(peaks,Nits1500,L"1500 nits",scene->nits==1500);
    item(peaks,Nits3000,L"3000 nits",scene->nits==3000);
    item(display,ToggleTen,L"Toggle high-precision output (Ctrl+T)",scene->tenBit);
    item(display,ToggleEnhanced,L"Enhanced color (NumPad +)",scene->enhanced);
    item(display,CompareEnhanced,L"Original / Enhanced comparison",scene->split&&!scene->quantizeComparison);
    item(display,Gradient,L"Smooth gradient test",scene->gradientTest);
    HMENU outputs=CreatePopupMenu(); AppendMenuW(display,MF_POPUP,(UINT_PTR)outputs,L"Output information");
    for(const auto &v:views) if(v.gfx){
        const auto &g=*v.gfx;
        std::wstring info=g.monitor+L" - "+(g.hdr?L"HDR":L"SDR")+
            (g.fp16?L" / FP16 scRGB":g.tenOutput?L" / 10-bit":L" / 8-bit")+
            L" / target "+std::to_wstring(scene->nits)+L" nits / Windows max "+
            (g.reportedPeak>0?std::to_wstring(int(std::lround(g.reportedPeak)))+L" nits":L"unknown");
        AppendMenuW(outputs,MF_STRING|MF_GRAYED,0,info.c_str());
    }
    item(display,CompareTen,L"Simulated 8-bit / high precision",scene->split&&scene->quantizeComparison);
    HMENU pattern=submenu(L"Pattern and palette");
    item(pattern,Next,L"Fade to next pattern");
    item(pattern,PreviousPattern,L"Previous pattern (Backspace)");
    HMENU preferences=submenu(L"Settings");
    item(preferences,TransitionSettings,L"Time between patterns and fading...");
    item(preferences,ToggleStartup,L"Start with Windows",startWithWindows());
    item(pattern,ForwardPalette,L"Next palette"); item(pattern,BackPalette,L"Previous palette");
    item(pattern,SaveFavorite,L"Save favorite palette"); item(pattern,Favorite,L"Recall favorite palette");
    item(pattern,ToggleVivid,L"Vivid grayscale palettes (modern only, V; experimental)",scene->vividPalette);
    item(pattern,LongerHold,L"Hold pattern longer"); item(pattern,ShorterHold,L"Advance pattern sooner");
    item(pattern,SavePatternDuration,L"Save current pattern duration as default");
    HMENU speed=submenu(L"Speed and frame rate");
    item(speed,Faster,L"Faster palette"); item(speed,Slower,L"Slower palette"); item(speed,ResetSpeed,L"Reset palette speed");
    item(speed,SavePaletteSpeed,L"Save current palette speed as default");
    item(speed,LowerCap,L"Lower frame cap ([)");item(speed,RaiseCap,L"Raise frame cap (])");
    HMENU caps=CreatePopupMenu();AppendMenuW(speed,MF_POPUP,(UINT_PTR)caps,L"Frame cap presets");
    const int capValues[]={30,60,120,144,165,240,360,500};
    for(int i=0;i<8;i++){
        auto label=std::to_wstring(capValues[i])+L" FPS";
        item(caps,Cap30+i,label.c_str(),scene->fpsCap==capValues[i]);
    }
    HMENU overlays=submenu(L"Overlays");
    item(overlays,KeyHelp,L"Keyboard summary",scene->helpVisible);
    item(overlays,PatternInfo,L"Preset, resolution, color and pattern (F4)",scene->infoVisible);
    item(overlays,FpsHud,L"Frames per second",scene->fpsVisible);
    item(root,LaunchHdrTest,L"HDR nits comparison...");
    item(root,LaunchAnsi,L"Launch ANSiWarp (fullscreen terminal)");
    item(root,scene->paused?Resume:Pause,scene->paused?L"Resume":L"Pause");
    item(root,Quit,L"Quit");
    POINT p;GetCursorPos(&p);SetForegroundWindow(control);
    TrackPopupMenu(root,TPM_RIGHTBUTTON,p.x,p.y,0,control,nullptr);
    DestroyMenu(root);PostMessageW(control,WM_NULL,0,0);
}
LRESULT CALLBACK wnd(HWND w, UINT m, WPARAM wp, LPARAM lp)
{
    try
    {
        if (m == WM_COPYDATA)
        {
            auto d = (COPYDATASTRUCT *)lp;
            if (!d || !d->lpData || d->cbData < 2 || d->cbData > 65536 || d->cbData % 2)
                return 0;
            const wchar_t *str = (const wchar_t *)d->lpData;
            if (str[d->cbData / 2 - 1] != 0)
                return 0;
            if (d->dwData == 2)
            {
                reply = str;
                return 1;
            }
            if (w != control || d->dwData != 1 || !scene)
                return 0;
            wstring result;
            bool ok = true;
            try
            {
                result = apply(parse(str));
            }
            catch (const std::exception &e)
            {
                result = wide(e.what());
                ok = false;
                if (place == Wall && views.empty())
                    changePlace(returnPlace);
            }
            COPYDATASTRUCT response{2, DWORD((result.size() + 1) * 2), (void *)result.c_str()};
            SendMessageTimeoutW((HWND)wp, WM_COPYDATA, (WPARAM)w, (LPARAM)&response, SMTO_ABORTIFHUNG, 1000, nullptr);
            return ok;
        }
        if (w == control && m == taskbarMsg && taskbarMsg)
        {
            addTray();
            if (place == Wall)
                requestRebuild();
            return 0;
        }
        if (w == control && m == WM_COMMAND && lp == 0 && HIWORD(wp) == 0)
        {
            action(LOWORD(wp));
            return 0;
        }
        if (w == control && m == WM_APP + 1)
        {
            if (lp == WM_RBUTTONUP || lp == WM_LBUTTONUP)
                menu();
            return 0;
        }
        if (m == WM_DISPLAYCHANGE && w == control)
        {
            if (place == Full)
            {
                MONITORINFO mi{sizeof(mi)};
                GetMonitorInfoW(MonitorFromWindow(mainWin, MONITOR_DEFAULTTONEAREST), &mi);
                RECT r = mi.rcMonitor;
                SetWindowPos(mainWin, nullptr, r.left, r.top, r.right - r.left, r.bottom - r.top,
                             SWP_NOZORDER | SWP_NOACTIVATE);
            }
            requestRebuild();
            return 0;
        }
        if(w!=mainWin && w!=control && scene && place==Full &&
           (m==WM_KEYDOWN||m==WM_SYSKEYDOWN||m==WM_CHAR||m==WM_RBUTTONUP))
            return SendMessageW(mainWin,m,wp,lp);
        if(w==mainWin && m==WM_CHAR && wp==L'?'){if(!(lp&(1u<<30)))action(KeyHelp);return 0;}
        if (w == mainWin && mainWin)
        {
            if(scene && scene->split && (m==WM_LBUTTONDOWN || (m==WM_MOUSEMOVE && (wp & MK_LBUTTON))))
            {
                RECT r{}; GetClientRect(w,&r); int x=short(LOWORD(lp));
                scene->divider=std::clamp(float(x)/std::max(1L,r.right),0.f,1.f);
                if(m==WM_LBUTTONDOWN) SetCapture(w);
                return 0;
            }
            if(m==WM_LBUTTONUP && GetCapture()==w){ReleaseCapture();return 0;}
            if (m == WM_RBUTTONUP) { menu(); return 0; }
            if (m == WM_CLOSE)
            {
                running = false;
                return 0;
            }
            if (m == WM_SIZE || m == WM_MOVE)
            {
                if (place != Wall)
                    requestRebuild();
                return 0;
            }
            if (m == WM_DPICHANGED && place == Window)
            {
                auto r = (RECT *)lp;
                SetWindowPos(w, nullptr, r->left, r->top, r->right - r->left, r->bottom - r->top, SWP_NOZORDER);
                return 0;
            }
            if (m == WM_SYSCHAR)
                return 0;
            if (m == WM_KEYDOWN || m == WM_SYSKEYDOWN)
            {
                if((GetKeyState(VK_CONTROL)&0x8000) && ((lp&(1u<<29)) || (GetKeyState(VK_MENU)&0x8000))){
                    int command=0;
                    switch(wp){
                    case 'S': if(!(lp&(1u<<30)))layoutMenu();return 0;
                    case VK_LEFT:case VK_NUMPAD4:command=WarpLeft;break;
                    case VK_RIGHT:case VK_NUMPAD6:command=WarpRight;break;
                    case VK_UP:case VK_NUMPAD8:command=WarpUp;break;
                    case VK_DOWN:case VK_NUMPAD2:command=WarpDown;break;
                    case VK_HOME:case VK_NUMPAD5:case VK_CLEAR:command=WarpReset;break;
                    case VK_ADD:case VK_OEM_PLUS:command=WarpGrow;break;
                    case VK_SUBTRACT:case VK_OEM_MINUS:command=WarpShrink;break;
                    }
                    if(command){action(command);return 0;}
                }
                if (lp & (1u << 30))
                    return 0;
                bool alt = (lp & (1u << 29)) != 0;
                if (alt && wp == VK_RETURN)
                    action(place == Full ? Windowed : Fullscreen);
                else if (wp == VK_F1 && (alt || (GetKeyState(VK_CONTROL) & 0x8000)))
                    action(ResetSpeed);
                else if (alt && wp == 'N') {
                    bool three=(GetKeyState(VK_CONTROL)&0x8000)!=0;
                    scene->nits=three ? (scene->nits<600?600:scene->nits<1500?1500:scene->nits<3000?3000:600)
                                     : (scene->nits==1500?3000:1500);
                    scene->feedback=L"HDR peak target: "+std::to_wstring(scene->nits)+L" nits";
                    scene->feedbackUntil=seconds()+2.5;
                }
                else if (alt && wp == 'O') action(CycleDecade);
                else if (wp == VK_ADD && alt && (GetKeyState(VK_CONTROL)&0x8000)) action(CompareEnhanced);
                else if (wp == VK_ADD) action(ToggleEnhanced);
                else if (wp == 'T' && (GetKeyState(VK_CONTROL)&0x8000)) action(alt?CompareEnhanced:ToggleTen);
                else if (alt && wp == 'D')
                    action(Wallpaper);
                else
                    switch (wp)
                    {
                    case 'O':
                        action(scene->decade == 0 ? Modern : Classic);
                        break;
                    case VK_BACK: action(PreviousPattern);break;
                    case 'N':
                    case VK_SPACE:
                        action(Next);
                        break;
                    case VK_F1: action(KeyHelp);break;
                    case VK_F4: action(PatternInfo);break;
                    case VK_F5: action(FpsHud);break;
                    case VK_OEM_4: action(LowerCap);break;
                    case VK_OEM_6: action(RaiseCap);break;
                    case 'C': case 'P':
                        action(alt || (GetKeyState(VK_MENU)&0x8000) ? ((GetKeyState(VK_CONTROL)&0x8000)?SaveFavorite:Favorite) :
                               (GetKeyState(VK_SHIFT)&0x8000)?BackPalette:ForwardPalette);
                        break;
                    case VK_PAUSE:
                        action(scene->paused ? Resume : Pause);
                        break;
                    case 'V': action(ToggleVivid);break;
                    case 'K':
                        warpNewPalette(&scene->paletteState);
                        scene->feedback=L"Random palette";scene->feedbackUntil=seconds()+2.5;
                        break;
                    case 'L':
                        scene->locked = !scene->locked;
                        scene->feedback=scene->locked?L"Pattern locked":L"Pattern unlocked";scene->feedbackUntil=seconds()+2.5;
                        break;
                    case VK_UP:
                        action(LongerHold);
                        break;
                    case VK_DOWN:
                        action(ShorterHold);
                        break;
                    case VK_NUMPAD5:
                    case VK_CLEAR: // Center keypad key with Num Lock off
                    case VK_OEM_PLUS:
                        action(ResetSpeed);
                        break;
                    case VK_LEFT:
                        action(Slower);
                        break;
                    case VK_RIGHT:
                        action(Faster);
                        break;
                    case VK_ESCAPE:
                        if (place == Full)
                            action(Windowed);
                        break;
                    case 'Q':
                        action(Quit);
                        break;
                    default:
                        return DefWindowProcW(w, m, wp, lp);
                    }
                return 0;
            }
        }
    }
    catch (const std::exception &e)
    {
        if (place == Wall)
        {
            try
            {
                changePlace(returnPlace);
            }
            catch (...)
            {
            }
        }
        MessageBoxA(nullptr, e.what(), "AcidWarp 2030", MB_ICONERROR);
        return 0;
    }
    return DefWindowProcW(w, m, wp, lp);
}
void regClass(const wchar_t *name)
{
    WNDCLASSW wc{};
    wc.lpfnWndProc = wnd;
    wc.hInstance = GetModuleHandleW(nullptr);
    wc.lpszClassName = name;
    wc.hCursor = LoadCursor(nullptr, IDC_ARROW);
    wc.hIcon = LoadIcon(nullptr, IDI_APPLICATION);
    if (!RegisterClassW(&wc))
        throw std::runtime_error("Window class registration failed");
}
void showHelp(){showConsoleHelp(help);}
bool scrollLockOn()
{
    // Read the foreground input queue, including while wallpaper owns no focus.
    DWORD target = GetWindowThreadProcessId(GetForegroundWindow(), nullptr);
    DWORD current = GetCurrentThreadId();
    bool attached = target && target != current && AttachThreadInput(current, target, TRUE);
    bool on = (GetKeyState(VK_SCROLL) & 1) != 0;
    if (attached) AttachThreadInput(current, target, FALSE);
    return on;
}
int runApplication()
{
    HINSTANCE inst=GetModuleHandleW(nullptr);
    try
    {
        SetProcessDpiAwarenessContext(DPI_AWARENESS_CONTEXT_PER_MONITOR_AWARE_V2);
        auto line = GetCommandLineW();
        Request r;
        try { r = parse(line); } catch(const std::exception &) { r.help = true; }
        if (r.help)
        {
            showHelp();
            return 0;
        }
        if(r.hdrTest) return runHdrVisualTest();
        if(r.ansi){
            int initial=r.era>=0?r.era:readValue(L"Modern",1);
            const int decades[]={0,4,1,2,3};
            return runAnsiWarp(decades[std::clamp(initial,0,4)],r.nits>=0?r.nits:readValue(L"PeakNits",1500),
                options().number("Animation","PaletteStepMilliseconds",Scene::originalInterval*1000,5,1000)/1000,
                int(options().number("Animation","PatternHoldSeconds",20,5,300)),r.ansiFullscreen);
        }
        // Hold ownership until the controller is ready; simultaneous launches wait for initialization.
        HANDLE gate = CreateMutexW(nullptr, FALSE, L"Local\\Claire.AcidWarp2030.Startup.1");
        if (!gate)
            throw std::runtime_error("Cannot open startup mutex");
        auto lock = WaitForSingleObject(gate, 15000);
        if (lock != WAIT_OBJECT_0 && lock != WAIT_ABANDONED)
            throw std::runtime_error("Startup timeout");
        regClass(viewClass);
        if (HWND other = FindWindowW(controlClass, nullptr))
        {
            ReleaseMutex(gate);
            CloseHandle(gate);
            HWND client = CreateWindowW(viewClass, L"", 0, 0, 0, 0, 0, HWND_MESSAGE, nullptr, inst, nullptr);
            COPYDATASTRUCT d{1, DWORD((wcslen(line) + 1) * 2), line};
            DWORD_PTR result = 0;
            bool sent = SendMessageTimeoutW(other, WM_COPYDATA, (WPARAM)client, (LPARAM)&d, SMTO_ABORTIFHUNG, r.status ? 2000 : 12000,
                                            &result) != 0;
            DestroyWindow(client);
            output(reply.empty() ? L"Controller did not acknowledge the command" : reply, !sent || !result, r.status);
            return sent && result ? 0 : 1;
        }
        if (r.defaultsOnly() || r.status || r.action == Quit)
        {
            save(L"Modern", r.defaultEra);
            save(L"Fullscreen", r.defaultFull);
            save(L"PeakNits", r.defaultNits);
            ReleaseMutex(gate);
            CloseHandle(gate);
            output(r.status ? L"Stopped" : r.defaultNits >= 0 ? L"Default HDR peak brightness set to " + std::to_wstring(r.defaultNits) + L" nits." : L"OK", false, r.status);
            return 0;
        }
        regClass(controlClass);
        control = CreateWindowW(controlClass, L"AcidWarp2030 controller", WS_POPUP, 0, 0, 0, 0, nullptr, nullptr, inst,
                                nullptr);
        if (!control)
            throw std::runtime_error("Controller window failed");
        save(L"Modern", r.defaultEra);
        save(L"Fullscreen", r.defaultFull);
        int startEra = r.era >= 0 ? r.era : readValue(L"Modern",1);
        save(L"PeakNits", r.defaultNits);
        scene = std::make_unique<Scene>(startEra != 0);
        scene->nits=r.nits>=0?r.nits:std::clamp(readValue(L"PeakNits",3000),80,10000);
        if(startEra>=2 && startEra<=4) scene->setDecade(startEra-1);
        auto savedLayout=options().get("MultiMonitor","Layout","Different");
        layout=savedLayout=="Same"?Same:savedLayout=="Span"?Span:Different;
        multiFullscreen=options().get("MultiMonitor","Fullscreen","off")=="on";
        loadGeometry();
        if(!options().exists()){
            persistGeometry();
            save(L"Modern",startEra);save(L"Fullscreen",read(L"Fullscreen",true));save(L"PeakNits",scene->nits);
            options().update({{"Animation","PaletteStepMilliseconds","54.925493"},{"Animation","PatternHoldSeconds","20"}});
        }
        persistGeometry();
        scene->interval=options().number("Animation","PaletteStepMilliseconds",Scene::originalInterval*1000,5,1000)/1000;
        scene->holdLength=savedAnimationRange("PatternHoldSeconds",20,1);
        scene->holdSeconds=int(std::lround(scene->holdLength.choose(scene->rng)));
        scene->fadeLength=savedAnimationRange("FadeSeconds",3);
        scene->crossfadeLength=savedAnimationRange("CrossfadeSeconds",0);
        scene->feedback = std::to_wstring(1990+10*scene->decade)+L"s mode";
        scene->feedbackUntil = seconds() + 4;
        mainWin = CreateWindowW(viewClass, title, WS_OVERLAPPEDWINDOW, CW_USEDEFAULT, CW_USEDEFAULT, 960, 640, nullptr,
                                nullptr, inst, nullptr);
        if (!mainWin)
            throw std::runtime_error("Visualizer window failed");
        ShowWindow(mainWin, SW_SHOW);
        UpdateWindow(mainWin);
        GetWindowPlacement(mainWin, &saved);
        Place initial = r.place >= 0 ? Place(r.place) : read(L"Fullscreen", true) ? Full : Window;
        if (initial != Window)
            changePlace(initial);
        else
            makeViews();
        action(r.action);
        taskbarMsg = RegisterWindowMessageW(L"TaskbarCreated");
        addTray();
        ReleaseMutex(gate);
        CloseHandle(gate);
        if(!r.readyEvent.empty()){
            HANDLE ready=OpenEventW(EVENT_MODIFY_STATE,FALSE,r.readyEvent.c_str());
            if(ready){SetEvent(ready);CloseHandle(ready);}
        }
        timeBeginPeriod(1);
        bool scrollArmed = !scrollLockOn();
        double capabilityCheck=seconds()+1;
        while (running)
        {
            MSG msg;
            while (PeekMessageW(&msg, nullptr, 0, 0, PM_REMOVE))
            {
                if(transitionDialog&&IsDialogMessageW(transitionDialog,&msg))continue;
                TranslateMessage(&msg);
                DispatchMessageW(&msg);
            }
            if (!running)
                break;
            double now = seconds();
            if(now>=capabilityCheck && !dirty){
                capabilityCheck=now+1;
                for(auto &v:views) if(v.gfx && IsWindow(v.hwnd) && v.gfx->capabilitiesChanged()){
                    requestRebuild();break;
                }
            }
            bool scrollState = scrollLockOn();
            if (!scrollState) scrollArmed = true;
            bool hold = scrollArmed && scrollState;
            if (hold != scrollLocked) {
                scrollLocked = hold;
                scene->feedback = hold ? L"Scroll Lock: pattern held" : L"Scroll Lock: pattern hold off";
                scene->feedbackUntil = now + 2.5;
            }
            scene->scrollLocked = scrollLocked;
            if (place == Wall && !dirty)
            {
                for (auto &v : views)
                    if (!IsWindow(v.hwnd))
                    {
                        requestRebuild();
                        break;
                    }
            }
            if (dirty && now >= refreshAt)
            {
                try
                {
                    makeViews();
                }
                catch (...)
                {
                    if (place != Wall)
                        throw;
                    releaseViews();
                    dirty = true;
                    refreshAt = now + 1;
                }
            }
            std::set<Scene*> stepped;
            double wake = now + .1;
            if (place == Wall || !IsIconic(mainWin))
            {
                for (auto &v : views)
                {
                    if (!v.gfx || !IsWindow(v.hwnd))
                        continue;
                    Scene &animation = *v.animation;
                    if (&animation!=scene.get())
                    {
                        if(animation.decade!=scene->decade) animation.setDecade(scene->decade);
                        animation.centerX=scene->centerX;animation.centerY=scene->centerY;animation.scale=scene->scale;
                        animation.nits=scene->nits; animation.enhanced=scene->enhanced; animation.vividPalette=scene->vividPalette; animation.gradientTest=scene->gradientTest; animation.quantizeComparison=scene->quantizeComparison; animation.tenBit=scene->tenBit; animation.split=scene->split; animation.divider=scene->divider;
                        animation.feedback=scene->feedback; animation.feedbackUntil=scene->feedbackUntil; animation.infoVisible=scene->infoVisible; animation.helpVisible=scene->helpVisible; animation.fpsVisible=scene->fpsVisible; animation.fpsCap=scene->fpsCap;
                        animation.paused = scene->paused;
                        animation.locked = scene->locked;
                        animation.scrollLocked = scrollLocked;
                        if(animation.holdLength.text()!=scene->holdLength.text()){animation.holdLength=scene->holdLength;animation.holdSeconds=int(std::lround(animation.holdLength.choose(animation.rng)));}
                        animation.fadeLength=scene->fadeLength;animation.crossfadeLength=scene->crossfadeLength;
                        if (animation.interval != scene->interval) animation.setIntervalMs(scene->intervalMs());
                    }
                    if(stepped.insert(&animation).second) animation.step(now);
                    v.gfx->frame(animation, now);
                    wake = std::min(wake, v.gfx->deadline);
                }
            }
            DWORD ms = DWORD(std::clamp((wake - seconds()) * 1000., 0., 100.));
            MsgWaitForMultipleObjectsEx(0, nullptr, std::max(1ul, ms), QS_ALLINPUT, MWMO_INPUTAVAILABLE);
        }
        timeEndPeriod(1);
        Shell_NotifyIconW(NIM_DELETE, &tray);
        releaseViews();
        DestroyWindow(mainWin);
        DestroyWindow(control);
        return 0;
    }
    catch (const std::exception &e)
    {
        output(wide(e.what()), true);
        return 1;
    }
}
int wmain()
{
    synchronizeReadmesAtStartup();
    Request request;
    try{request=parse(GetCommandLineW());}
    catch(...){request.help=true;}
    if(!request.readyEvent.empty() || request.help || request.ansi || request.hdrTest || request.status || request.defaultsOnly() ||
       request.action==Quit || FindWindowW(controlClass,nullptr))
        return runApplication();
    // Console commands keep the caller waiting. A visualizer runs in a
    // detached child, so launching it still returns control to the shell.
    DWORD clients[2];
    if(GetConsoleProcessList(clients,2)==1)ShowWindow(GetConsoleWindow(),SW_HIDE);
    wchar_t exe[32768];GetModuleFileNameW(nullptr,exe,32768);
    std::wstring eventName=L"Local\\Claire.AcidWarp2030.Ready."+std::to_wstring(GetCurrentProcessId())+L"."+std::to_wstring(GetTickCount64());
    HANDLE ready=CreateEventW(nullptr,TRUE,FALSE,eventName.c_str());
    if(!ready){output(L"Could not create startup event.",true,true);return 1;}
    std::wstring line=std::wstring(GetCommandLineW())+L" --internal-worker \""+eventName+L"\"";
    STARTUPINFOW startup{sizeof(startup)};PROCESS_INFORMATION process{};
    if(!CreateProcessW(exe,line.data(),nullptr,nullptr,FALSE,CREATE_NO_WINDOW,nullptr,nullptr,&startup,&process)){
        CloseHandle(ready);output(L"Could not start AcidWarp.",true,true);return 1;
    }
    HANDLE signals[]={ready,process.hProcess};
    DWORD result=WaitForMultipleObjects(2,signals,FALSE,15000);
    DWORD code=1;
    if(result==WAIT_OBJECT_0)code=0;
    else if(result==WAIT_OBJECT_0+1)GetExitCodeProcess(process.hProcess,&code);
    else output(L"AcidWarp startup timed out.",true,true);
    CloseHandle(process.hThread);CloseHandle(process.hProcess);CloseHandle(ready);
    return int(code);
}
