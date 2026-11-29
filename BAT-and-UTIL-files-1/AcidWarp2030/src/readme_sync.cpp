#define NOMINMAX
#include "readme_sync.hpp"
#include <windows.h>
#include <filesystem>
#include <fstream>
#include <string>
#include <stdexcept>
namespace {
namespace fs=std::filesystem;
std::string contents(const fs::path &path){
    std::ifstream input(path,std::ios::binary);
    if(!input)throw std::runtime_error("Cannot read README file.");
    std::string text{std::istreambuf_iterator<char>(input),{}};
    if(input.bad())throw std::runtime_error("README read failed.");
    return text;
}
fs::path unused(const fs::path &path,const fs::path &archive={}){
    auto candidate=path;int index=0;
    while(fs::exists(candidate)||(!archive.empty()&&fs::exists(archive/candidate.filename())))
        candidate=path.parent_path()/(path.stem().wstring()+L" ("+std::to_wstring(++index)+L")"+path.extension().wstring());
    return candidate;
}
struct Lock {
    HANDLE handle=nullptr;bool owned=false;
    Lock(){
        handle=CreateMutexW(nullptr,FALSE,L"Local\\Claire.AcidWarp2030.ReadmeSync.1");
        if(!handle)throw std::runtime_error("Cannot open README synchronization mutex.");
        DWORD result=WaitForSingleObject(handle,1000);
        owned=result==WAIT_OBJECT_0||result==WAIT_ABANDONED;
    }
    ~Lock(){if(owned)ReleaseMutex(handle);if(handle)CloseHandle(handle);}
};
void warn(const std::string &error){
    std::string message="README synchronization: "+error+"\r\n";
    OutputDebugStringA(message.c_str());
    HANDLE output=GetStdHandle(STD_ERROR_HANDLE);
    if(output&&output!=INVALID_HANDLE_VALUE){DWORD written=0;WriteFile(output,message.data(),DWORD(message.size()),&written,nullptr);}
}
void archiveFile(const fs::path &file,const fs::path &archive){
    // Never overwrite or permanently delete a backup or failed staging file.
    fs::rename(file,unused(archive/file.filename()));
}
}
void synchronizeReadmesAtStartup(){
    try{
        Lock lock;if(!lock.owned){warn("Another startup is synchronizing the README files; skipped this check.");return;}
        wchar_t executable[32768];DWORD length=GetModuleFileNameW(nullptr,executable,32768);
        if(!length||length==32768)throw std::runtime_error("Cannot locate the executable directory.");
        fs::path home=fs::path(executable).parent_path();
        fs::path root=home/L"README.md",docs=home/L"docs"/L"README.md";
        bool hasRoot=fs::exists(root),hasDocs=fs::exists(docs);
        if(!hasRoot&&!hasDocs)return;
        if((hasRoot&&!fs::is_regular_file(root))||(hasDocs&&!fs::is_regular_file(docs)))
            throw std::runtime_error("README path is not a regular file.");
        if(hasRoot&&hasDocs&&fs::equivalent(root,docs))return;
        fs::path source=hasRoot?root:docs,destination=hasRoot?docs:root;
        if(hasRoot&&hasDocs){
            if(contents(root)==contents(docs))return;
            // Deterministic tie: the root README wins; the other is backed up.
            if(fs::last_write_time(docs)>fs::last_write_time(root)){source=docs;destination=root;}
        }
        const auto sourceTime=fs::last_write_time(source);
        const auto sourceText=contents(source);
        const bool existed=fs::exists(destination);
        const auto destinationTime=existed?fs::last_write_time(destination):fs::file_time_type{};
        const auto oldText=existed?contents(destination):std::string{};
        fs::create_directories(destination.parent_path());
        fs::path archive=home/L"backups";
        fs::create_directories(archive);
        fs::path backup;
        if(existed){
            SYSTEMTIME time{};GetLocalTime(&time);wchar_t stamp[32]{};
            swprintf_s(stamp,L"%04u%02u%02u%02u%02u",time.wYear,time.wMonth,time.wDay,time.wHour,time.wMinute);
            backup=unused(destination.wstring()+L".bak."+stamp+L".replaced-by-chatgpt.bak",archive);
            fs::copy_file(destination,backup);
            if(contents(backup)!=oldText)throw std::runtime_error("README backup verification failed; original left unchanged.");
        }
        fs::path pending=unused(destination.wstring()+L".sync.pending");
        fs::copy_file(source,pending);
        if(contents(pending)!=sourceText)throw std::runtime_error("Staged README verification failed; original left unchanged.");
        fs::last_write_time(pending,sourceTime);
        // Editors can modify either document outside our startup mutex.
        // Recheck both inputs before committing; preserve all files on failure.
        if(fs::last_write_time(source)!=sourceTime||contents(source)!=sourceText||
           fs::exists(destination)!=existed||
           (existed&&(fs::last_write_time(destination)!=destinationTime||contents(destination)!=oldText))){
            archiveFile(pending,archive);
            if(!backup.empty())archiveFile(backup,archive);
            throw std::runtime_error("A README changed during synchronization; both originals were preserved. Retry at next startup.");
        }
        if(!MoveFileExW(pending.c_str(),destination.c_str(),MOVEFILE_WRITE_THROUGH|(existed?MOVEFILE_REPLACE_EXISTING:0))){
            archiveFile(pending,archive);
            if(!backup.empty())archiveFile(backup,archive);
            throw std::runtime_error("Cannot replace README; original was preserved.");
        }
        if(contents(destination)!=sourceText)throw std::runtime_error("Installed README verification failed; replacement backup was preserved.");
        if(!backup.empty())archiveFile(backup,archive);
    }catch(const std::exception &error){warn(error.what());}
}
