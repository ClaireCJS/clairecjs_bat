#pragma once
#include <algorithm>
#include <cmath>
#include <random>
#include <sstream>
#include <stdexcept>
#include <string>
struct DurationRange {
    double low=0,high=0;
    DurationRange(double value=0):low(value),high(value){}
    static DurationRange parse(std::string text,double minimum=0,double maximum=3600){
        auto number=[&](std::string value){
            if(value.find_first_not_of("0123456789. \t")!=std::string::npos)throw std::invalid_argument("Use seconds or a range such as 10-30.");
            size_t end=0;double result=std::stod(value,&end);
            if(value.find_first_not_of(" \t",end)!=std::string::npos||!std::isfinite(result)||result<minimum||result>maximum)
                throw std::invalid_argument("Duration is outside the allowed range.");
            return result;
        };
        size_t dash=text.find('-');
        DurationRange result;result.low=number(text.substr(0,dash));
        result.high=dash==std::string::npos?result.low:number(text.substr(dash+1));
        if(result.low>result.high)throw std::invalid_argument("The first number must not exceed the second.");
        return result;
    }
    static std::string number(double value){std::ostringstream text;text.precision(8);text<<value;return text.str();}
    std::string text()const{return number(low)+(low==high?"":"-"+number(high));}
    double choose(std::mt19937 &rng)const{return low==high?low:std::uniform_real_distribution<double>(low,high)(rng);}
    std::wstring describe(const std::wstring &name)const{
        auto wide=[](const std::string &s){return std::wstring(s.begin(),s.end());};
        if(low!=high)return L"Random "+name+L" between "+wide(number(low))+L" and "+wide(number(high))+L" seconds";
        return name+L": "+wide(number(low))+(low==1?L" second":L" seconds");
    }
};
