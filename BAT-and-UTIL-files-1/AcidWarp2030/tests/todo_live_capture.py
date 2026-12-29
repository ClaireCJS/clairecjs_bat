"""Capture the installed GUI on its HDR output and the older SDL executable."""
import ctypes as ct
from ctypes import wintypes as W
from pathlib import Path
import re
import shutil
import subprocess
import sys
import time

import numpy as np
from PIL import Image, ImageDraw

ROOT = Path(__file__).resolve().parents[1]
OLD = Path(r"C:\new\AcidWarp (SDLAcidWarp).deprecated-by-better-sdl-port")
CAPTURE, REPORT = map(lambda value: Path(value).resolve(), sys.argv[1:])
SCRATCH = REPORT.with_name(REPORT.name + "-captures")
SCRATCH = ROOT / "build" / SCRATCH.name
SCRATCH.mkdir()
RUN = ROOT / "tests" / "runs" / SCRATCH.name
RUN.mkdir(parents=True)
TEST_EXE = RUN / "AcidWarp2030.exe"
shutil.copyfile(ROOT / "AcidWarp2030.exe", TEST_EXE)
TEST_EXE.with_suffix(".ini").write_text(
    "[Warp]\nCenterX=.5\nCenterY=.5\nScale=1\n"
    "[MultiMonitor]\nFullscreen=off\nLayout=Different\n"
    "[Animation]\nPatternHoldSeconds=300\nFadeSeconds=0.5\nCrossfadeSeconds=0\n",
    encoding="utf-8",
)

user = ct.windll.user32
user.FindWindowW.restype = W.HWND
user.GetSubMenu.restype = W.HMENU
user.SendMessageW.restype = ct.c_ssize_t
user.GetSubMenu.argtypes = (W.HMENU, ct.c_int)
user.GetMenuItemCount.argtypes = (W.HMENU,)
user.GetMenuItemID.argtypes = (W.HMENU, ct.c_int)
user.GetMenuStringW.argtypes = (W.HMENU, W.UINT, W.LPWSTR, ct.c_int, W.UINT)
user.SetProcessDpiAwarenessContext(ct.c_void_p(-4))

def wait_for(probe, timeout=8):
    deadline = time.monotonic() + timeout
    while time.monotonic() < deadline:
        value = probe()
        if value:
            return value
        time.sleep(.05)
    raise RuntimeError("Timed out waiting for " + probe.__name__)

def cli(*args):
    return subprocess.check_output([str(TEST_EXE), *args], timeout=10).decode(errors="replace").strip()

def capture(handle, name):
    path = SCRATCH / (name + ".rgba16")
    subprocess.run([str(CAPTURE), "--raw", str(path), str(handle)], check=True, timeout=15)
    width, height = np.fromfile(path, dtype="<u4", count=2)
    pixels = np.memmap(path, mode="r", dtype="<f2", offset=8, shape=(height, width, 4))
    # WGC FP16 output is linear scRGB, with nominal 80 cd/m2 per unit.
    return np.asarray(pixels[:, :, :3], dtype=np.float32) * 80

def preview(rgb, exposure=203):
    # One fixed SDR preview curve for every frame. Measurements use the raw data.
    positive = np.maximum(rgb,0)
    peak = positive.max(axis=2,keepdims=True)
    ratio = positive / np.maximum(peak, .0001)
    mapped = ratio * (peak / (peak + exposure))
    code = np.where(mapped <= .0031308, 12.92 * mapped, 1.055 * mapped ** (1/2.4) - .055)
    return Image.fromarray(np.clip(code*255+.5,0,255).astype(np.uint8))

def montage(name, frames, columns=3):
    w,h=428,260
    result=Image.new("RGB",(columns*w,((len(frames)+columns-1)//columns)*(h+30)),"#141722")
    draw=ImageDraw.Draw(result)
    for index,(label,array) in enumerate(frames):
        x,y=(index%columns)*w,(index//columns)*(h+30)
        im=preview(array)
        im.thumbnail((w-12,h),Image.Resampling.LANCZOS)
        draw.text((x+8,y+7),label,fill="white")
        result.paste(im,(x+6,y+27))
    with (REPORT / name).open("xb") as target:
        result.save(target,"PNG")

def command_ids(controller):
    assert user.PostMessageW(controller,0x8001,0,0x205)
    popup=wait_for(lambda:user.FindWindowW("#32768",None))
    menu=user.SendMessageW(popup,0x1E1,0,0)
    names={}
    def scan(handle):
        for index in range(user.GetMenuItemCount(handle)):
            child=user.GetSubMenu(handle,index)
            if child:
                scan(child)
            else:
                name=ct.create_unicode_buffer(224)
                user.GetMenuStringW(handle,index,name,224,0x400)
                names[name.value]=user.GetMenuItemID(handle,index)
    try:
        scan(menu)
    finally:
        user.SendMessageW(controller,0x1F,0,0)
    return names

def mid(rgb):
    h,w,_=rgb.shape
    return rgb[h//4:h*3//4,w//5:w*4//5]

def stats(rgb):
    view=mid(rgb)
    peak=view.max(axis=2)
    luma=view @ np.array([.2126,.7152,.0722],dtype=np.float32)
    spread=np.divide(peak-view.min(axis=2),np.maximum(peak,1e-6))
    select=peak >= max(20,np.percentile(peak,75))
    return (float(np.max(peak)),float(np.percentile(luma,95)),float(np.median(spread[select])) if np.any(select) else 0.)

assert cli("--status")=="Stopped","The graphical copy must be idle for this test."
p=subprocess.Popen([str(TEST_EXE),"--internal-worker","todo","--windowed","--mode","2030s"],
                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    controller=wait_for(lambda:user.FindWindowW("Claire.AcidWarp2030.Controller.1",None))
    hwnd=wait_for(lambda:user.FindWindowW("Claire.AcidWarp2030.View.1","AcidWarp 2030"))
    cli("--pause")
    # Pattern 12 is a simple ring with deterministic geometry. Use the same
    # field as the previous live capture regardless of the initial shuffle.
    for _ in range(40):
        state=cli("--status")
        if re.search(r"\bpattern=12\b",state):
            break
        cli("--next")
        wait_for(lambda:"fading=0" in cli("--status"))
    else:
        raise RuntimeError("Could not pin pattern 12")
    ids=command_ids(controller)
    def command(name):
        assert user.PostMessageW(controller,0x111,ids[name],0)
        time.sleep(.15)
    def palette(number):
        for _ in range(9):
            if re.search(r"\bpalette=(\d+)",cli("--status"))[1]==str(number):
                return
            command("Next palette")
        raise RuntimeError("Cannot select palette "+str(number))
    # The default focused monitor is DISPLAY2 on the reference machine.
    hdr=wait_for(lambda:(s if "HDR" in (s:=cli("--status")) and "reported_peak=" in s else None))
    print("HDR monitor negotiated:",hdr.splitlines()[1],flush=True)
    status_lines=[hdr.splitlines()[0]]
    palette(0)
    frames=[]
    values={}
    for preset in (600,1500,3000):
        cli("--nits",str(preset))
        time.sleep(.3)
        status_lines.append(cli("--status").splitlines()[1])
        arr=capture(hwnd,f"hdr-{preset}")
        frames.append((f"Target {preset} nits | RGBW | enhanced",arr))
        values[preset]=stats(arr)
    assert values[3000][0] <= float(re.search(r"reported_peak=([\d.]+)",status_lines[-1])[1])*1.02
    assert values[3000][1] >= values[1500][1] > values[600][1],values
    command("Original / Enhanced comparison")
    split=capture(hwnd,"split-3000")
    # Compare bright colors on each branch against matching coordinates in full frame.
    enhanced=frames[-1][1]
    h,w,_=enhanced.shape
    ys=slice(h//4,h*3//4)
    right=slice(w*55//100,w*83//100)
    left=slice(w*17//100,w*45//100)
    assert np.allclose(split[ys,right],enhanced[ys,right],atol=1)
    orig_peak=float(split[ys,left,:].max())
    enhance_peak=float(enhanced[ys,left,:].max())
    assert orig_peak > enhance_peak,(orig_peak,enhance_peak)
    command("Original / Enhanced comparison")
    montage("hdr-targets.png",frames+[("3000 target | original left / enhanced right",split)],2)
    colors=[]
    gray_stats=[]
    for family in (1,2):
        palette(family)
        time.sleep(.25)
        before=capture(hwnd,f"gray-{family}")
        command("Vivid grayscale palettes (modern only, V; experimental)")
        after=capture(hwnd,f"vivid-{family}")
        command("Vivid grayscale palettes (modern only, V; experimental)")
        gray_stats.append((family,stats(before),stats(after)))
        assert gray_stats[-1][1][2] < .01 and gray_stats[-1][2][2] > .1
        # Shader preserves palette black, including the broad black interval in family 2.
        black=np.max(np.abs(mid(before)),axis=2)<.01
        if np.any(black):
            assert np.max(np.abs(mid(after)[black]))<.1
        colors.extend([(f"Upstream palette {family} | vivid off",before),
                       (f"Upstream palette {family} | vivid on",after)])
    montage("vivid-gray.png",colors,2)
    report=[
        "AcidWarp HDR capture, installed executable with isolated sidecar",
        *status_lines,
        "Central crop metrics: max scRGB channel (signal nits), luma proxy p95 (signal nits), median RGB spread for bright samples",
        *[f"Target {n}: {values[n]}" for n in values],
        f"Target 3000 split: matched left crop peaks original {orig_peak:.1f}, enhanced {enhance_peak:.1f}; right agrees with full enhanced capture",
        *[f"Grayscale family {f}, off={a}, on={b}" for f,a,b in gray_stats],
        "Raw captures were taken from the real composited HDR-monitor window.",
        "Signal-domain luma and RGB spread are not optical measurements.",
    ]
    with (REPORT/"hdr-live.txt").open("x",encoding="utf-8") as stream:
        stream.write("\n".join(report)+"\n")
    print("\n".join(report[5:]),flush=True)
finally:
    if p.poll() is None:
        cli("--quit")
        p.wait(timeout=10)

# The older SDL window is exercised without changing the desktop's display mode.
legacy=subprocess.Popen([str(OLD/"acidwarp.exe"),"-n","-d","60"],cwd=OLD,
                        stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
old=None
try:
    old=wait_for(lambda:user.FindWindowW(None,"Acidwarp"))
    def press(vk):
        user.PostMessageW(old,0x100,vk,1)
        user.PostMessageW(old,0x101,vk,0xC0000001)
    time.sleep(3)
    first=capture(old,"older-sdl-motion-0")
    second=capture(old,"older-sdl-motion-1")
    assert np.max(np.abs(mid(first)-mid(second)))>1,"SDL scene did not animate"
    press(ord("P"))
    time.sleep(.25)
    paused=capture(old,"older-sdl-paused-0")
    again=capture(old,"older-sdl-paused-1")
    assert np.array_equal(mid(paused),mid(again)),"SDL P did not pause"
    press(ord("P"))
    press(ord("N"))
    time.sleep(2)
    following=capture(old,"older-sdl-next")
    assert np.max(np.abs(mid(paused)-mid(following)))>1,"SDL N did not advance"
    bounds=W.RECT()
    assert user.GetClientRect(old,ct.byref(bounds))
    montage("older-sdl-live.png",[("Older SDL | running",first),("P | paused",paused),("N | next",following)])
    (REPORT/"older-sdl-live.txt").write_text(
        f"Older SDL executable: {OLD/'acidwarp.exe'}\n"
        f"Client: {bounds.right}x{bounds.bottom}; arguments: -n -d 60\n"
        "PASS: running frames differ, P holds the central client pixels, P and N advance again.\n"
        "The legacy executable selects its initial palette and pattern at runtime.\n",encoding="utf-8")
finally:
    if legacy.poll() is None:
        if old:
            user.PostMessageW(old,0x10,0,0)
        try: legacy.wait(timeout=5)
        except subprocess.TimeoutExpired:
            legacy.terminate()
            legacy.wait(timeout=5)
