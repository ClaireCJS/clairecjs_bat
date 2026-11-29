static HWND transitionDialog=nullptr;
static DurationRange transitionValue(HWND dialog,int row){
    wchar_t text[128]{};GetDlgItemTextW(dialog,1001+row,text,128);
    std::string value;for(wchar_t letter:std::wstring(text)){if(letter>127)throw std::invalid_argument("Use numeric seconds.");value.push_back(char(letter));}
    return DurationRange::parse(value,row==0?1:0);
}
static bool transitionDescriptions(HWND dialog){
    bool valid=true;
    const wchar_t *names[]={L"time between patterns",L"fade length",L"crossfade length"};
    for(int row=0;row<3;row++){
        std::wstring description;
        try{
            auto value=transitionValue(dialog,row);
            description=value.describe(names[row]);
            if(row==2&&value.high==0)description=L"Disabled (default). Experimental overlap of two patterns.";
            else if(row==2)description+=L" (experimental; replaces the fade through black)";
        }catch(...){description=row==0?L"Enter 1-3600 seconds, or a range such as 10-30.":L"Enter 0-3600 seconds, or a range such as 10-30.";valid=false;}
        SetDlgItemTextW(dialog,1101+row,description.c_str());
    }
    EnableWindow(GetDlgItem(dialog,IDOK),valid);EnableWindow(GetDlgItem(dialog,1005),valid);
    return valid;
}
static INT_PTR CALLBACK transitionProcedure(HWND dialog,UINT message,WPARAM wp,LPARAM){
    if(message==WM_INITDIALOG){
        transitionDialog=dialog;
        DurationRange values[]={scene->holdLength,scene->fadeLength,scene->crossfadeLength};
        for(int row=0;row<3;row++){
            auto value=values[row].text();
            SendDlgItemMessageW(dialog,1001+row,EM_LIMITTEXT,64,0);
            SetDlgItemTextW(dialog,1001+row,std::wstring(value.begin(),value.end()).c_str());
        }
        transitionDescriptions(dialog);return TRUE;
    }
    if(message==WM_COMMAND){
        if(HIWORD(wp)==EN_CHANGE){transitionDescriptions(dialog);return TRUE;}
        int id=LOWORD(wp);
        if(id==IDCANCEL){DestroyWindow(dialog);return TRUE;}
        if(id==IDOK||id==1005){
            if(!transitionDescriptions(dialog))return TRUE;
            try{
                auto hold=transitionValue(dialog,0),fade=transitionValue(dialog,1),cross=transitionValue(dialog,2);
                if(id==1005)options().update({{"Animation","PatternHoldSeconds",hold.text()},
                    {"Animation","FadeSeconds",fade.text()},{"Animation","CrossfadeSeconds",cross.text()}});
                scene->holdLength=hold;scene->holdSeconds=int(std::lround(hold.choose(scene->rng)));
                scene->fadeLength=fade;scene->crossfadeLength=cross;
                scene->feedback=id==1005?L"Pattern transition defaults saved":L"Pattern transitions applied for this run";
                scene->feedbackUntil=seconds()+2.5;DestroyWindow(dialog);
            }catch(const std::exception &error){
                auto text=wide(error.what());MessageBoxW(dialog,text.c_str(),L"Could not apply settings",MB_ICONERROR);
            }return TRUE;
        }
    }
    if(message==WM_CLOSE){DestroyWindow(dialog);return TRUE;}
    if(message==WM_NCDESTROY){transitionDialog=nullptr;return FALSE;}
    return FALSE;
}
static void showTransitionSettings(){
    if(!transitionDialog){
        transitionDialog=CreateDialogParamW(GetModuleHandleW(nullptr),MAKEINTRESOURCEW(201),control,transitionProcedure,0);
        if(transitionDialog){
            RECT bounds{};GetWindowRect(transitionDialog,&bounds);
            MONITORINFO monitor{sizeof(monitor)};GetMonitorInfoW(MonitorFromWindow(mainWin,MONITOR_DEFAULTTONEAREST),&monitor);
            int width=bounds.right-bounds.left,height=bounds.bottom-bounds.top;
            SetWindowPos(transitionDialog,nullptr,monitor.rcWork.left+(monitor.rcWork.right-monitor.rcWork.left-width)/2,
                monitor.rcWork.top+(monitor.rcWork.bottom-monitor.rcWork.top-height)/2,0,0,SWP_NOSIZE|SWP_NOZORDER|SWP_NOACTIVATE);
        }
    }
    if(!transitionDialog)throw std::runtime_error("Could not open transition settings.");
    ShowWindow(transitionDialog,SW_SHOW);SetForegroundWindow(transitionDialog);
}
static DurationRange savedAnimationRange(const char *key,double fallback,double minimum=0){
    try{return DurationRange::parse(options().get("Animation",key,DurationRange(fallback).text()),minimum);}
    catch(...){return DurationRange(fallback);}
}
