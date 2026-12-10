"""Pin DOS, older SDL and current generators to the same inputs and compare their output."""
from pathlib import Path
from hashlib import sha256
import re
import shutil
import subprocess
import sys

import numpy as np
from PIL import Image, ImageDraw

root = Path(__file__).resolve().parents[1]
older = Path(r"C:\new\AcidWarp (SDLAcidWarp).deprecated-by-better-sdl-port") / "src"
dos = root / "archive/dos-4.10"
current = root / "src/upstream"
output = Path(sys.argv[1]).resolve()
stage = root / "build" / (output.name + "-classic")
i=0
while stage.exists():
    i+=1
    stage=root / "build" / f"{output.name}-classic ({i})"
stage.mkdir()
gcc = shutil.which("gcc.exe")
if not gcc:
    raise RuntimeError("Run with i686 MinGW GCC on PATH")
patterns = (0, 5, 12, 22, 39)
seed = 2030
palettes = (0, 1, 2, 3)

def function(path, prefix):
    source = path.read_text(encoding="latin-1")
    start = source.index(prefix)
    body = source.index("{", start)
    braces = 1
    # Strip comments before matching braces, keeping the function's C tokens.
    contents = re.sub(r"/\*.*?\*/|//[^\n]*", "", source[body+1:], flags=re.S)
    for end, char in enumerate(contents):
        if char == "{":
            braces += 1
        elif char == "}":
            braces -= 1
        if braces == 0:
            return source[start:body] + "{" + contents[:end+1]
    raise ValueError(f"Unterminated generator in {path}")

main = r"""
#include <fcntl.h>
#include <io.h>
#include <stdio.h>
#include <string.h>
#include "handy.h"
#include "lut.h"
void initPalArray(UCHAR *p,int type);
#ifdef NATIVE
#include "acidwarp.h"
#include "rolnfade.h"
int abort_draw;
void disp_setPalette(UCHAR *p){ (void)p; }
#else
extern int RedRollDirection, GrnRollDirection, BluRollDirection;
extern UINT FadeCompleteFlag;
#ifdef DOS
#include "acidwarp.h"
int ExitFlag;
void loadAllDACRegs(UCHAR *p){ (void)p; }
#else
#include "rolnfade.h"
#endif
FIXTURE_GENERATOR
#endif

int main(void){
    const int patterns[] = {0,5,12,22,39};
    const int palettes[] = {0,1,2,3};
    static UCHAR frame[320*200];
    UCHAR pal[768];
    int i, j, k;
    _setmode(_fileno(stdout), _O_BINARY);
    for(i=0;i<5;i++){
        memset(frame,0,sizeof frame);
        srand(2030);
#ifdef NATIVE
        generate_image(patterns[i],frame,160,100,320,200,256,320);
#elif defined(DOS)
        generate_image(patterns[i],frame,160,100,320,200,256);
#else
        generate_image(patterns[i],frame,319/2,199/2,319,199,255);
#endif
        fwrite(frame,1,sizeof frame,stdout);
    }
    for(i=0;i<4;i++){
        memset(pal,0,sizeof pal);
        initPalArray(pal,palettes[i]);
        fwrite(pal,1,sizeof pal,stdout);
    }
    for(j=0;j<2;j++){
        /* Capture the first 67 steps from consistent channel directions and RNG. */
        memset(pal,0,sizeof pal);
        initPalArray(pal,0);
        srand(2030);
#ifdef NATIVE
        WarpPalette state={0};
        state.FadeCompleteFlag=1;
        memcpy(state.main,pal,sizeof pal);
#else
        RedRollDirection=GrnRollDirection=BluRollDirection=0;
        FadeCompleteFlag=0;
#ifdef DOS
        memcpy(MainPalArray,pal,sizeof pal);
#endif
#endif
        for(k=0;k<67;k++){
            fwrite(pal,1,sizeof pal,stdout);
#ifdef NATIVE
            warpFadeInAndRotate(&state);
            memcpy(pal,state.main,sizeof pal);
#elif defined(DOS)
            if(j) rolNFadeBlkMainPalArrayNLoadDAC();
            else rollMainPalArrayAndLoadDACRegs();
            memcpy(pal,MainPalArray,sizeof pal);
#else
            if(j) rolNFadeBlkMainPalArrayNLoadDAC(pal);
            else rollMainPalArrayAndLoadDACRegs(pal);
#endif
        }
    }
    return ferror(stdout)!=0;
}
"""
def run_fixture(label, source, kind, generator_file=None):
    generated = stage / (label + ".c")
    harness = main
    if generator_file:
        harness = harness.replace("FIXTURE_GENERATOR", function(generator_file, "int generate_image("))
    with generated.open("x",encoding="utf-8") as stream:
        stream.write(harness)
    exe = generated.with_suffix(".exe")
    args = [gcc,"-std=gnu99","-O2","-x","c",f"-D{kind}","-I",str(source)]
    if kind == "DOS":
        # The original DOS compiler's memory-model keywords and DAC are outside
        # these frame/array tests. Supply only an empty replacement for <dos.h>.
        (stage/"dos.h").touch(exist_ok=False)
        args.extend(["-Dfar=","-D_far=","-Dinterrupt=","-Dmin(a,b)=((a)<(b)?(a):(b))","-I",str(stage)])
    inputs = [generated,source/"lut.c",source/"palinit.c",source/"rolnfade.c"]
    if kind == "NATIVE":
        inputs += [source/"img_int.c"]
    command=args+list(map(str,inputs))+["-o",str(exe)]
    subprocess.run(command,check=True,cwd=stage)
    return subprocess.check_output([str(exe)],cwd=stage,timeout=15)

def unpack(data):
    expected=5*320*200+(4+2*67)*768
    assert len(data)==expected,(len(data),expected)
    pixels=np.frombuffer(data[:5*320*200],np.uint8).reshape(5,200,320)
    tables=np.frombuffer(data[5*320*200:],np.uint8).reshape(4+2*67,256,3)
    return pixels,tables[:4],tables[4:71],tables[71:]

dos_frames,dos_pal,dos_roll,dos_fade=unpack(run_fixture("dos",dos,"DOS",dos/"ACIDWARP.C"))
old_frames,old_pal,old_roll,old_fade=unpack(run_fixture("older-sdl",older,"OLDER",older/"acidwarp.c"))
new_frames,new_pal,new_roll,_=unpack(run_fixture("native",current,"NATIVE"))

def save(image,name,**kwargs):
    with (output/name).open("xb") as stream:
        image.save(stream,"GIF" if name.endswith(".gif") else "PNG",**kwargs)

def panel(grid,title):
    w,h=320,200
    im=Image.new("RGB",(w*3,(h+27)*len(grid)+30),"#141722")
    paint=ImageDraw.Draw(im)
    paint.text((8,8),title,fill="white")
    for y,row in enumerate(grid):
        for x,(label,pixel,palette) in enumerate(row):
            paint.text((x*w+8,30+y*(h+27)+5),label,fill="white")
            im.paste(Image.fromarray((palette[pixel]*4).astype(np.uint8)),(x*w,30+y*(h+27)+24))
    return im

labels=("DOS source", "Older SDL source", "AcidWarp 2030 source")
frames=(dos_frames,old_frames,new_frames)
initials=(dos_pal,old_pal,new_pal)
grid=[]
for row,pattern in enumerate(patterns):
    palette=palettes[row%len(palettes)]
    grid.append([(f"{name} | pattern {pattern} | palette {palette}",f[row],starts[palette])
                 for name,f,starts in zip(labels,frames,initials)])
save(panel(grid,"320x200 raw indexed field | fixed seed 2030 | palette tick 0"),"classic-patterns.png")

rolls=(dos_roll,old_roll,new_roll)
clock=(65536/1193180,.030,65536/1193180)
def at_time(seconds, decay=False):
    active=(dos_fade,old_fade,new_roll) if decay else rolls
    tiles=[]
    for i,(label,pixels,table,period) in enumerate(zip(labels,frames,active,clock)):
        tick=int(seconds/period)
        palette=table[tick]
        if decay and i==2:
            # Native default is a 3 s linear fade through black; 1.5 s falls
            # on the scene switch, where the outgoing pattern is fully black.
            # The shader uses this as a gain before the original color transfer.
            palette=(palette*np.clip(1-seconds/1.5,0,1)).astype(np.uint8)
        tiles.append((f"{label} | tick {tick}",pixels[2],palette))
    return tiles
save(panel([at_time(0),at_time(.5),at_time(1)],"Same wall time | 0 seconds, 0.5 seconds, 1 second"),"classic-cadence.png")
save(panel([at_time(0,True),at_time(.75,True),at_time(1.5,True)],"Fade out | 0 seconds, 0.75 seconds, 1.5 seconds"),"classic-fades.png")
gif=[panel([at_time(i/20)],"Two second palette sample | 20 snapshots/second") for i in range(40)]
save(gif[0],"classic-cadence.gif",save_all=True,append_images=gif[1:],duration=50,loop=0)

def digest(array):
    return sha256(array.tobytes()).hexdigest()[:16]
def black_tick(table):
    return next((i for i,p in enumerate(table) if np.max(p)==0),None)
metrics=[
    "Pinned classic fixture: 320x200, shared Windows CRT RNG seed 2030, initial palette ticks and wall times fixed.",
    "Older SDL uses its native inclusive bounds, center (159,99), 255 color argument.",
    "DOS source and native use dimensions 320x200, center (160,100), 256 color argument.",
    "All formula/lookup/palette sources are compiled from disk; the DOS hardware DAC is stubbed.",
    "The standalone DOS and SDL programs are not running in this fixture. The older SDL executable has a separate live report.",
]
for i,pat in enumerate(patterns):
    same_d=float(np.mean(dos_frames[i]==new_frames[i])*100)
    same_s=float(np.mean(old_frames[i]==new_frames[i])*100)
    metrics.append(f"Pattern {pat:2}: DOS/native pixels {same_d:.2f}% exact; old SDL/native {same_s:.2f}% exact; SHA256 prefixes "+", ".join(digest(f[i]) for f in frames))
for i in palettes:
    metrics.append(f"Palette {i}: DOS/native equal={np.array_equal(dos_pal[i],new_pal[i])}; old SDL/native equal={np.array_equal(old_pal[i],new_pal[i])}")
metrics.extend([
    "At one second: DOS 18 palette steps, SDL nominal 33, native 18.",
    f"Controlled fade-to-black from palette 0 reaches all-zero at DOS tick {black_tick(dos_fade)}, older SDL tick {black_tick(old_fade)}.",
    "The native default fade reaches black at 1.5 s, then fades the next pattern in for 1.5 s.",
    "Fade snapshots use 6-bit palette data expanded by four. Native snapshots model its palette gain for comparison.",
])
with (output/"classic-fixture.txt").open("x",encoding="utf-8") as stream:
    stream.write("\n".join(metrics)+"\n")
print("\n".join(metrics))
