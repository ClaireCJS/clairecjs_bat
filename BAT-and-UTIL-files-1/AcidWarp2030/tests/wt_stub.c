// Test stand-in for wt.exe. It records launch arguments and exits.
#include <windows.h>
int WINAPI wWinMain(HINSTANCE instance,HINSTANCE previous,LPWSTR args,int show){
    wchar_t file[32768];
    DWORD n=GetEnvironmentVariableW(L"ACIDWARP_WT_STUB_LOG",file,32768);
    if(n==0||n>=32768)return 2;
    HANDLE out=CreateFileW(file,GENERIC_WRITE,0,NULL,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,NULL);
    if(out==INVALID_HANDLE_VALUE)return 3;
    LPCWSTR command=GetCommandLineW();
    DWORD bytes=(lstrlenW(command)+1)*sizeof(wchar_t),written=0;
    BOOL ok=WriteFile(out,command,bytes,&written,NULL);
    CloseHandle(out);
    return ok&&written==bytes?0:4;
}
