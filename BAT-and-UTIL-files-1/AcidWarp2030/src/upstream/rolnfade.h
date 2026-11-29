#pragma once
typedef struct WarpPalette {
    int RedRollDirection, GrnRollDirection, BluRollDirection;
    unsigned int FadeCompleteFlag;
    unsigned char main[256 * 3], target[256 * 3];
    int paletteTypeNum, fade_dir;
} WarpPalette;
void warpNewPalette(WarpPalette *state);
void warpFadeInAndRotate(WarpPalette *state);
void warpBeginFadeOut(WarpPalette *state, int toblack);
int warpFadeOut(WarpPalette *state);
void warpApplyPalette(WarpPalette *state);
void warpInitRolNFade(WarpPalette *state, int logo);

void newPalette(void);
void fadeInAndRotate(void);
void beginFadeOut(int toblack);
int fadeOut(void);
void initRolNFade(int logo);
void applyPalette(void);

