#pragma once
// Interactive help uses a private console screen buffer and restores its caller.
void showConsoleHelp(const wchar_t *text);
int runAnsiWarp(int decade,int nits,double interval,int hold,bool tryFullscreen);
