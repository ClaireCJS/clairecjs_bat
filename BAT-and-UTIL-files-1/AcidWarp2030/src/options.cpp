#include "options.hpp"
#include <windows.h>
#include <fstream>
#include <sstream>
#include <stdexcept>
#include <algorithm>
#include <cmath>
Options::Options(){
    wchar_t exe[32768];DWORD n=GetModuleFileNameW(nullptr,exe,32768);
    if(!n||n==32768)throw std::runtime_error("Cannot find INI location");
    file=exe;file.replace_extension(L".ini");
}
static std::string readFile(const std::filesystem::path &p){
    std::ifstream in(p,std::ios::binary);
    if(!in)throw std::runtime_error("Cannot read options");
    return {std::istreambuf_iterator<char>(in),{}};
}
static std::string trim(const std::string &s){
    auto a=s.find_first_not_of(" \t\r");
    return a==std::string::npos?"":s.substr(a,s.find_last_not_of(" \t\r")-a+1);
}
static bool equal(std::string a,std::string b){
    auto lower=[](unsigned char c){return char(std::tolower(c));};
    std::transform(a.begin(),a.end(),a.begin(),lower);
    std::transform(b.begin(),b.end(),b.begin(),lower);return a==b;
}
std::string Options::get(const char *section,const char *key,const std::string &fallback) const{
    if(!exists())return fallback;
    std::istringstream in(readFile(file));std::string s,current;
    while(std::getline(in,s)){
        s=trim(s);if(s.empty()||s[0]==';'||s[0]=='#')continue;
        if(s.front()=='['&&s.back()==']'){current=s.substr(1,s.size()-2);continue;}
        auto pos=s.find('=');
        if(equal(current,section)&&pos!=std::string::npos&&equal(trim(s.substr(0,pos)),key))return trim(s.substr(pos+1));
    }return fallback;
}
double Options::number(const char *section,const char *key,double fallback,double low,double high) const{
    try{auto s=get(section,key,"");size_t end;double n=std::stod(s,&end);
        if(end==s.size()&&std::isfinite(n)&&n>=low&&n<=high)return n;
    }catch(const std::invalid_argument&){}catch(const std::out_of_range&){}
    return fallback;
}
static std::filesystem::path unused(std::filesystem::path p){
    auto first=p;int i=0;
    while(std::filesystem::exists(p))p=first.parent_path()/(first.stem().wstring()+L" ("+std::to_wstring(++i)+L")"+first.extension().wstring());
    return p;
}
void Options::update(const std::vector<IniChange> &changes){
    std::string original=exists()?readFile(file):"; AcidWarp 2030 options\r\n; Warp center is normalized to the canvas. 0.5, 0.5 and scale 1 are original.\r\n; Layout is Different, Same or Span. Animation timing is independent of FPS.\r\n";
    std::vector<std::string> lines;std::istringstream in(original);std::string line;
    while(std::getline(in,line)){if(!line.empty()&&line.back()=='\r')line.pop_back();lines.push_back(line);}
    for(const auto &change:changes){
        std::string section;size_t begin=lines.size(),end=lines.size(),match=lines.size();
        for(size_t i=0;i<lines.size();i++){
            auto s=trim(lines[i]);
            if(!s.empty()&&s.front()=='['&&s.back()==']'){
                if(equal(section,change.section)&&end==lines.size())end=i;
                section=s.substr(1,s.size()-2);if(equal(section,change.section))begin=i;
            }else{
                auto pos=s.find('=');
                if(equal(section,change.section)&&pos!=std::string::npos&&equal(trim(s.substr(0,pos)),change.key))match=i;
            }
        }
        std::string entry=change.key+" = "+change.value;
        if(match<lines.size())lines[match]=entry;
        else if(begin<lines.size())lines.insert(lines.begin()+end,entry);
        else{lines.push_back("");lines.push_back("["+change.section+"]");lines.push_back(entry);}
    }
    std::string text;for(const auto &s:lines)text+=s+"\r\n";if(text==original)return;
    std::filesystem::path backup;
    if(exists()){
        SYSTEMTIME t;GetLocalTime(&t);wchar_t stamp[32];
        swprintf_s(stamp,L"%04u%02u%02u%02u%02u",t.wYear,t.wMonth,t.wDay,t.wHour,t.wMinute);
        backup=unused(file.wstring()+L".bak."+stamp+L".replaced-by-chatgpt.bak");
        std::filesystem::copy_file(file,backup);
        if(readFile(backup)!=original)throw std::runtime_error("INI backup mismatch");
    }
    auto pending=unused(file.wstring()+L".pending");
    {std::ofstream out(pending,std::ios::binary);out<<text;out.flush();if(!out)throw std::runtime_error("Cannot write options");}
    if(readFile(pending)!=text)throw std::runtime_error("INI verification failed");
    if(!MoveFileExW(pending.c_str(),file.c_str(),MOVEFILE_REPLACE_EXISTING|MOVEFILE_WRITE_THROUGH))throw std::runtime_error("Cannot install options");
    if(!backup.empty()){
        auto archive=file.parent_path()/L"backups";std::filesystem::create_directories(archive);
        std::filesystem::rename(backup,unused(archive/backup.filename()));
    }
}
