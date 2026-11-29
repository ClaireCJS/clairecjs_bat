#include <stdlib.h>
#include <string.h>

#include "handy.h"
#include "acidwarp.h"
#include "rolnfade.h"
#include "palinit.h"
#include "display.h"

static void roll_rgb_palArray(WarpPalette *state, UCHAR *MainpalArray);
static void maybeInvertSubPalRollDirection(WarpPalette *state);
static int fadePalArrayToWhite (UCHAR *MainpalArray);
static int fadePalArrayToBlack (UCHAR *MainpalArray);
static int fadePalArrayToTarget (UCHAR *palArrayBeingChanged,
                                 UCHAR *targetPalArray);

static void rotatebackward(int color, UCHAR *Pal)
{
  int temp;
  int x;
  
  temp = Pal[((254)*3)+3+color];

  for(x=(254); x >= 1; --x)
    Pal[(x*3)+3+color] = Pal[(x*3)+color];
  Pal[(1*3)+color] = temp; 
  
}

static void rotateforward(int color, UCHAR *Pal)
{  
  int temp;
  int x;
  
  temp = Pal[(1*3)+color];
  for(x=1; x < 255; ++x)
    Pal[x*3+color] = Pal[(x*3)+3+color]; 
  Pal[((256)*3)-3+color] = temp;
}


static void rollMainPalArrayAndLoadDACRegs(WarpPalette *state, UCHAR *MainPalArray)
{
        maybeInvertSubPalRollDirection(state);
        roll_rgb_palArray(state, MainPalArray);
		disp_setPalette(MainPalArray);
}


static void rolNFadeWhtMainPalArrayNLoadDAC(WarpPalette *state, UCHAR *MainPalArray)
{
/* Fade to white, and keep the palette rolling while the fade is in progress.	*/
	if (!state->FadeCompleteFlag)
	{
		if (fadePalArrayToWhite(MainPalArray) == DONE)
			state->FadeCompleteFlag = 1;
                rollMainPalArrayAndLoadDACRegs(state, MainPalArray);
	}
}

static void rolNFadeBlkMainPalArrayNLoadDAC(WarpPalette *state, UCHAR *MainPalArray)
{
/* Fade to black, and keep the palette rolling while the fade is in progress.   */
	if (!state->FadeCompleteFlag)
	{
		if (fadePalArrayToBlack (MainPalArray) == DONE)
			state->FadeCompleteFlag = 1;
                rollMainPalArrayAndLoadDACRegs(state, MainPalArray);
	}
}

static void rolNFadeMainPalAryToTargNLodDAC(WarpPalette *state, UCHAR *MainPalArray, UCHAR *TargetPalArray)
{
/* Fade from one palette to a new palette, and keep the palette rolling while the fade is in progress.	*/
	if (!state->FadeCompleteFlag)
	{
		if (fadePalArrayToTarget (MainPalArray, TargetPalArray) == DONE)
			state->FadeCompleteFlag = 1;

		maybeInvertSubPalRollDirection(state);
		roll_rgb_palArray(state, MainPalArray);
		roll_rgb_palArray(state, TargetPalArray);
		disp_setPalette(MainPalArray);
	}
	else
    rollMainPalArrayAndLoadDACRegs(state, MainPalArray);
}

/* WARNING! This is the function that handles the case of the SPECIAL PALETTE TYPE.
   This palette type is special in that there is no specific palette assigned to its
   palette number. Rather the palette is morphed from one static palette to another.
   The effect is quite interesting.
*/

static void rolNFadMainPalAry2RndTargNLdDAC(WarpPalette *state, UCHAR *MainPalArray,
                                            UCHAR *TargetPalArray)
{
	if (fadePalArrayToTarget (MainPalArray, TargetPalArray) == DONE)
         initPalArray (TargetPalArray, RANDOM (NUM_PALETTE_TYPES));

	maybeInvertSubPalRollDirection(state);
	roll_rgb_palArray(state, MainPalArray);
    roll_rgb_palArray(state, TargetPalArray);
    disp_setPalette(MainPalArray);
}

/**********************************************************************************/

/* These routines do the actual fading of a palette array to white, black,
	or to the values of another ("target") palette array.
*/

static int fadePalArrayToWhite (UCHAR *palArray)
{
/* Returns DONE if the entire palette is white, else NOT_DONE */

	int palByteNum, num_white = 0;

	for (palByteNum = 3; palByteNum < 768; ++palByteNum)
	{
		if (palArray[palByteNum] < 63)	/* Increment every color in the palette array until it becomes white.	*/
			++palArray[palByteNum];
		else
			++num_white;
	}

	return ((num_white >= 765) ? DONE : NOT_DONE);
}

static int fadePalArrayToBlack (UCHAR *palArray)
{	/* Returns DONE if the entire palette is black, else NOT_DONE	 */
	int palByteNum, num_black = 0;

	for (palByteNum = 3; palByteNum < 768; ++palByteNum)
	{
		if (palArray[palByteNum] > 0)		/* Decrement every color in the palette array until it becomes black.	*/
			--palArray[palByteNum];
		else
			++num_black;
	}

	return ((num_black >= 765) ? DONE : NOT_DONE);
}

/* Increments (fades) every color in palArrayBeingChanged closer to the corresponding color in targetPalArray.	*/

static int fadePalArrayToTarget (UCHAR *palArrayBeingChanged,
                                 UCHAR *targetPalArray)
{													/* Returns DONE if the two palette arrays are equal, else NOT_DONE.	*/
	int palByteNum, num_equal = 0;

	for (palByteNum = 3; palByteNum < 768; ++palByteNum)
	{
		if   (palArrayBeingChanged[palByteNum] < targetPalArray[palByteNum])
			 ++palArrayBeingChanged[palByteNum];
    else if (palArrayBeingChanged[palByteNum] > targetPalArray[palByteNum])
			 --palArrayBeingChanged[palByteNum];
		else
			++num_equal;
	}

	return ((num_equal >= 765) ? DONE : NOT_DONE);
}

/**********************************************************************************/

/* Rolls the R, G, and B components of the palette ONE place in the direction specified by r, g, and b.	*/
static void roll_rgb_palArray(WarpPalette *state, UCHAR *Pal)
{
    if (!state->RedRollDirection)
         rotateforward(RED,Pal);
    else
         rotatebackward(RED,Pal);

    if(!state->GrnRollDirection)
         rotateforward(GREEN,Pal);
    else
         rotatebackward(GREEN,Pal);

    if(!state->BluRollDirection)
         rotateforward(BLUE,Pal);
    else
         rotatebackward(BLUE,Pal);
}

/* This routine switches the current direction of one of the sub-palettes (R, G, or B) with probability
 * 1/DIRECTN_CHANGE_PERIOD_IN_TICKS, when it is called by the timer ISR.  Only one color direction can change at a time.
 */

static void maybeInvertSubPalRollDirection(WarpPalette *state)
{
  switch (RANDOM(DIRECTN_CHANGE_PERIOD_IN_TICKS))
	{
		case 0 :
			state->RedRollDirection = !state->RedRollDirection;
		break;

		case 1 :
			state->GrnRollDirection = !state->GrnRollDirection;
		break;

		case 2 :
			state->BluRollDirection = !state->BluRollDirection;
		break;
	}
}

void warpNewPalette(WarpPalette *state)
{
  state->paletteTypeNum = RANDOM(NUM_PALETTE_TYPES + 1);
  if (state->paletteTypeNum >= NUM_PALETTE_TYPES) {
    /* Beginning special morphing palette */
    initPalArray(state->target, RANDOM(NUM_PALETTE_TYPES));
  } else {
    /* Fading to specific constant palette */
    initPalArray(state->target, state->paletteTypeNum);
    state->FadeCompleteFlag = FALSE; /* Fade-in needed next */
  }
}

/* This does not return status because a constantly
 * morphing palette never finishes morphing.
 */
void warpFadeInAndRotate(WarpPalette *state)
{
  if (state->paletteTypeNum == NUM_PALETTE_TYPES) {
    rolNFadMainPalAry2RndTargNLdDAC(state, state->main,state->target);
  } else if (!state->FadeCompleteFlag) {
    rolNFadeMainPalAryToTargNLodDAC(state, state->main,state->target);
  } else {
    rollMainPalArrayAndLoadDACRegs(state, state->main);
  }
}

void warpBeginFadeOut(WarpPalette *state, int toblack)
{
  if (toblack || RANDOM(2) == 0) {
    state->fade_dir = 1;
  } else {
    state->fade_dir = 0;
  }
  state->FadeCompleteFlag = 0;
}

/* Returns 1 when faded completely to white or black */
int warpFadeOut(WarpPalette *state)
{
  if (state->fade_dir) {
    rolNFadeBlkMainPalArrayNLoadDAC(state, state->main);
  } else {
    rolNFadeWhtMainPalArrayNLoadDAC(state, state->main);
  }
  return state->FadeCompleteFlag;
}

/* Normally, palette is applied automatically. This only needs to be
 * called from outside rolnfade.c when a new SDL surface is created
 * and colour cycling is paused.
 */
void warpApplyPalette(WarpPalette *state)
{
  disp_setPalette(state->main);
}

void warpInitRolNFade(WarpPalette *state, int logo)
{
  if (logo) {
    initPalArray(state->main, RGBW_LIGHTNING_PAL);
    memcpy(state->target, state->main, sizeof(state->target));
  } else {
    memset(state->main, 0, sizeof(state->main));
  }
  warpApplyPalette(state);
}

/* Preserve the upstream single-display SDL API. */
static WarpPalette defaultPalette;
void newPalette(void) { warpNewPalette(&defaultPalette); }
void fadeInAndRotate(void) { warpFadeInAndRotate(&defaultPalette); }
void beginFadeOut(int toblack) { warpBeginFadeOut(&defaultPalette, toblack); }
int fadeOut(void) { return warpFadeOut(&defaultPalette); }
void applyPalette(void) { warpApplyPalette(&defaultPalette); }
void initRolNFade(int logo) { warpInitRolNFade(&defaultPalette, logo); }
