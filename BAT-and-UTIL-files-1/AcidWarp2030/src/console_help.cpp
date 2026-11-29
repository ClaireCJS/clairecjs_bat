#define NOMINMAX
#include "console_help.hpp"
#include <climits>
#include <windows.h>
#include <algorithm>
#include <chrono>
#include <cmath>
#include <string>
#include <vector>
#include <sstream>
namespace {
constexpr double pi=3.141592653589793;
double clockSeconds(){
    return std::chrono::duration<double>(std::chrono::steady_clock::now().time_since_epoch()).count();
}
void writePlain(HANDLE output,const std::wstring &text){
    DWORD count;
    if(WriteConsoleW(output,text.data(),DWORD(text.size()),&count,nullptr))return;
    int n=WideCharToMultiByte(CP_UTF8,0,text.data(),int(text.size()),nullptr,0,nullptr,nullptr);
    std::string bytes(n,0);WideCharToMultiByte(CP_UTF8,0,text.data(),int(text.size()),bytes.data(),n,nullptr,nullptr);
    WriteFile(output,bytes.data(),DWORD(bytes.size()),&count,nullptr);
}
struct Screen {
    HANDLE original,input,buffer=INVALID_HANDLE_VALUE;
    DWORD inputMode=0;
    bool vt=false;
    int width=80,height=25;
    std::vector<CHAR_INFO> pixels;
    Screen(HANDLE output,HANDLE in):original(output),input(in){
        CONSOLE_SCREEN_BUFFER_INFO info{};
        GetConsoleScreenBufferInfo(output,&info);
        width=std::max(1,int(info.srWindow.Right-info.srWindow.Left+1));
        height=std::max(1,int(info.srWindow.Bottom-info.srWindow.Top+1));
        buffer=CreateConsoleScreenBuffer(GENERIC_READ|GENERIC_WRITE,FILE_SHARE_READ|FILE_SHARE_WRITE,
                                        nullptr,CONSOLE_TEXTMODE_BUFFER,nullptr);
        if(buffer==INVALID_HANDLE_VALUE)return;
        SMALL_RECT tiny{0,0,0,0};SetConsoleWindowInfo(buffer,TRUE,&tiny);
        SetConsoleScreenBufferSize(buffer,{SHORT(width),SHORT(height)});
        SMALL_RECT window{0,0,SHORT(width-1),SHORT(height-1)};
        SetConsoleWindowInfo(buffer,TRUE,&window);
        if(!SetConsoleActiveScreenBuffer(buffer)){CloseHandle(buffer);buffer=INVALID_HANDLE_VALUE;return;}
        CONSOLE_CURSOR_INFO cursor{20,FALSE};SetConsoleCursorInfo(buffer,&cursor);
        DWORD mode=0;GetConsoleMode(buffer,&mode);
        vt=SetConsoleMode(buffer,mode|ENABLE_VIRTUAL_TERMINAL_PROCESSING)!=0;
        GetConsoleMode(input,&inputMode);
        SetConsoleMode(input,(inputMode|ENABLE_WINDOW_INPUT|ENABLE_EXTENDED_FLAGS)&~ENABLE_QUICK_EDIT_MODE);
        resize();
    }
    ~Screen(){
        if(buffer!=INVALID_HANDLE_VALUE){
            if(vt)writePlain(buffer,L"\x1b[0m");
            SetConsoleMode(input,inputMode);
            SetConsoleActiveScreenBuffer(original);
            CloseHandle(buffer);
        }
    }
    void resize(){
        CONSOLE_SCREEN_BUFFER_INFO info{};
        if(GetConsoleScreenBufferInfo(buffer,&info)){
            width=std::max(1,int(info.srWindow.Right-info.srWindow.Left+1));
            height=std::max(1,int(info.srWindow.Bottom-info.srWindow.Top+1));
        }
        pixels.assign(size_t(width)*height,CHAR_INFO{});
    }
    void clear(WORD color=7){
        for(auto &p:pixels){p.Char.UnicodeChar=L' ';p.Attributes=color;}
    }
    void put(int x,int y,wchar_t c,WORD color){
        if(x>=0&&x<width&&y>=0&&y<height){auto &p=pixels[size_t(y)*width+x];p.Char.UnicodeChar=c;p.Attributes=color;}
    }
    void text(int x,int y,const std::wstring &s,WORD color){
        for(wchar_t c:s)put(x++,y,c,color);
    }
    void present(){
        SMALL_RECT area{0,0,SHORT(width-1),SHORT(height-1)};
        WriteConsoleOutputW(buffer,pixels.data(),{SHORT(width),SHORT(height)},{0,0},&area);
    }
};
const char *glyph(wchar_t letter){
    switch(letter){
    case L'A':return "01110100011000111111100011000110001";
    case L'C':return "01111100001000010000100001000001111";
    case L'I':return "11111001000010000100001000010011111";
    case L'D':return "11110100011000110001100011000111110";
    case L'W':return "10001100011000110101101011010101010";
    case L'R':return "11110100011000111110101001001010001";
    case L'P':return "11110100011000111110100001000010000";
    default:return "00000000000000000000000000000000000";
    }
}
void logo(Screen &s,int x,int y,int scale,WORD color){
    for(wchar_t c:std::wstring(L"ACIDWARP")){
        const char *bits=glyph(c);
        for(int row=0;row<7;row++)for(int col=0;col<5;col++)if(bits[row*5+col]=='1')
            for(int dy=0;dy<scale;dy++)for(int dx=0;dx<scale;dx++)
                s.put(x+col*scale+dx,y+row*scale+dy,L'\x2588',color);
        x+=6*scale;
    }
}
bool actionableKey(const KEY_EVENT_RECORD &key){
    if(!key.bKeyDown)return false;
    switch(key.wVirtualKeyCode){
    case VK_SHIFT:case VK_CONTROL:case VK_MENU:case VK_LWIN:case VK_RWIN:
    case VK_SNAPSHOT:case VK_CAPITAL:case VK_NUMLOCK:case VK_SCROLL:return false;
    }
    return !(key.dwControlKeyState&(LEFT_ALT_PRESSED|RIGHT_ALT_PRESSED));
}
void intro(Screen &s){
    const WORD colors[]={13,5,9,11,3,10,14,12};
    const wchar_t *shades=L" .:-=+*#%@";
    double start=clockSeconds();
    for(;;){
        double time=clockSeconds()-start;s.resize();
        double aspect=double(s.width)/std::max(1,s.height)*.5;
        for(int y=0;y<s.height;y++)for(int x=0;x<s.width;x++){
            double dx=(2.0*x/s.width-1)*aspect,dy=2.0*y/s.height-1;
            double radius=std::sqrt(dx*dx+dy*dy),angle=std::atan2(dy,dx);
            double phase=radius*22-13*time+std::sin(angle*5+time*3)*2+
                         std::sin(dx*8+time*4)*std::cos(dy*7-time*3);
            int band=int((std::sin(phase)+1)*4.49);
            int color=int((angle/pi+1)*8+radius*5-time*7);
            s.put(x,y,shades[std::clamp(band,0,9)],colors[(color%8+8)%8]);
        }
        int scale=std::clamp(std::min(s.width/55,s.height/10),1,4);
        // Two diagonal passes cross the entire current console viewport.
        double travel=std::fmod(time/2.5,1.0);
        int x=int(travel*(s.width+48*scale))-48*scale;
        int y=int(travel*(s.height+7*scale))-7*scale;
        logo(s,x+1,y+1,scale,0);
        logo(s,x,y,scale,colors[int(time*10)%8]|FOREGROUND_INTENSITY);
        int cometX=int(std::fmod(time*35,s.width+24))-24;
        int cometY=std::max(0,s.height-3-int(std::fmod(time*7,std::max(1,s.height-3))));
        s.text(cometX,cometY,L">>> ACIDWARP 2030 >>>",15);
        s.text(2,std::max(0,s.height-1),L"  ACIDWARP 2030  /  PRESS A KEY FOR HELP  ",colors[int(time*8)%8]);
        s.present();
        Sleep(25);
        DWORD available=0;GetNumberOfConsoleInputEvents(s.input,&available);
        while(available--){
            INPUT_RECORD record{};DWORD count=0;
            if(ReadConsoleInputW(s.input,&record,1,&count)&&record.EventType==KEY_EVENT&&
               actionableKey(record.Event.KeyEvent))return;
        }
    }
}
struct Line {std::wstring text;bool heading=false;};
std::vector<Line> wrap(const wchar_t *body,int width){
    std::wistringstream input(body);std::wstring line;std::vector<Line> lines;
    int columns=std::max(1,width-4);
    while(std::getline(input,line)){
        if(!line.empty()&&line.back()==L'\r')line.pop_back();
        bool heading=!line.empty()&&line.front()!=L' ';
        if(line.empty()){lines.push_back({L"",false});continue;}
        while(int(line.size())>columns){
            size_t cut=line.rfind(L' ',columns);
            if(cut==std::wstring::npos||cut==0)cut=columns;
            lines.push_back({line.substr(0,cut),heading});line.erase(0,cut);
            while(!line.empty()&&line.front()==L' ')line.erase(0,1);
        }
        lines.push_back({line,heading});
    }return lines;
}
}
void showConsoleHelp(const wchar_t *text){
    HANDLE out=GetStdHandle(STD_OUTPUT_HANDLE),in=GetStdHandle(STD_INPUT_HANDLE);
    DWORD outMode=0,inMode=0;
    if(!GetConsoleMode(out,&outMode)||!GetConsoleMode(in,&inMode)){writePlain(out,std::wstring(text)+L"\r\n");return;}
    Screen screen(out,in);
    if(screen.buffer==INVALID_HANDLE_VALUE){writePlain(out,std::wstring(text)+L"\r\n");return;}
    FlushConsoleInputBuffer(in);
    intro(screen);
    int offset=0,titleX=0,titleDirection=1;double start=clockSeconds(),titleStep=start;
    // Ignore input typed during the animation, then retain help until a new key.
    FlushConsoleInputBuffer(in);
    for(;;){
        screen.resize();screen.clear();
        int color=9+int((clockSeconds()-start)*5)%7;
        const std::wstring title=L"\x2726  ACIDWARP 2030  \x2726";
        int titleRange=std::max(0,screen.width-int(title.size()));
        titleX=std::clamp(titleX,0,titleRange);
        double now=clockSeconds();
        if(titleRange>0&&now-titleStep>=5.0/titleRange){
            if(titleX==titleRange)titleDirection=-1;
            else if(titleX==0)titleDirection=1;
            titleX+=titleDirection;
            titleStep=now;
        }
        if(screen.height>=18&&screen.width>=55){
            logo(screen,titleX,0,1,WORD(color));
            if(int(now*2)%2==0)screen.text(std::max(0,titleX),7,L"✦  ACIDWARP 2030  ✦",14);
            screen.text(2,8,std::wstring(std::max(0,screen.width-4),L'\x2500'),3);
        }else{
            screen.text(titleX,0,title,WORD(color));
            screen.text(2,1,std::wstring(std::max(0,screen.width-4),L'\x2500'),3);
        }
        auto lines=wrap(text,screen.width);
        int top=screen.height>=18&&screen.width>=55?9:3;
        int rows=std::max(1,screen.height-top-2);
        offset=std::clamp(offset,0,std::max(0,int(lines.size())-rows));
        for(int i=0;i<rows&&offset+i<int(lines.size());i++)
            screen.text(2,top+i,lines[offset+i].text,lines[offset+i].heading?WORD(9+(offset+i)%7):7);
        std::wstring footer=L"Up/Down/PgUp/PgDn scroll  |  Any other key returns";
        screen.text(2,screen.height-1,footer,13);
        screen.present();
        if(screen.vt){
            COORD pos{SHORT(std::min(2,screen.width-1)),SHORT(screen.height-1)};
            SetConsoleCursorPosition(screen.buffer,pos);
            writePlain(screen.buffer,L"\x1b[3;95m"+footer.substr(0,std::max(0,screen.width-3))+L"\x1b[0m");
        }
        DWORD wait=WaitForSingleObject(in,10);
        if(wait!=WAIT_OBJECT_0)continue;
        INPUT_RECORD record;DWORD count;
        if(!ReadConsoleInputW(in,&record,1,&count))break;
        if(record.EventType!=KEY_EVENT||!actionableKey(record.Event.KeyEvent))continue;
        switch(record.Event.KeyEvent.wVirtualKeyCode){
        case VK_UP:offset--;break;case VK_DOWN:offset++;break;
        case VK_PRIOR:offset-=rows;break;case VK_NEXT:offset+=rows;break;
        default:return;
        }
    }
}
#include "ansi_warp.inl"
