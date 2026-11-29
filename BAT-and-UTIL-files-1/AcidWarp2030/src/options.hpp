#pragma once
#include <filesystem>
#include <string>
#include <vector>
struct IniChange {std::string section,key,value;};
class Options {
    std::filesystem::path file;
public:
    Options();
    std::wstring path() const {return file.wstring();}
    bool exists() const {return std::filesystem::exists(file);}
    std::string get(const char*,const char*,const std::string&) const;
    double number(const char*,const char*,double,double,double) const;
    void update(const std::vector<IniChange>&);
};
