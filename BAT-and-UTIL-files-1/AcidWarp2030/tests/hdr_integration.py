"""Exercise the HDR application entry points on an interactive Windows desktop."""
import ctypes
from ctypes import wintypes as W
import pathlib
import re
import subprocess
import time
from smoke import exe, run, user, bounds

def read_status():
    state=run("--status")
    print(state,flush=True)
    return state

def key(w,vk,alt=False):
    user.SendMessageW(w,0x104 if alt else 0x100,vk,1 | (int(alt)<<29))
    time.sleep(.15)

def menu_actions(w):
    user.PostMessageW(w,0x205,0,0)
    time.sleep(.3)
    popup=user.FindWindowW("#32768",None)
    assert popup
    root=user.SendMessageW(popup,0x1e1,0,0)
    actions={}
    def walk(menu):
        for i in range(user.GetMenuItemCount(menu)):
            name=ctypes.create_unicode_buffer(200)
            user.GetMenuStringW(menu,i,name,200,0x400)
            child=user.GetSubMenu(menu,i)
            if child:walk(child)
            else:actions[name.value]=user.GetMenuItemID(menu,i)
    walk(root)
    ctrl=user.FindWindowW("Claire.AcidWarp2030.Controller.1",None)
    user.SendMessageW(ctrl,0x1f,0,0)
    return ctrl,actions

def wait_field(width,height):
    deadline=time.monotonic()+15
    while time.monotonic()<deadline:
        state=run("--status")
        if f"field={width}x{height}" in state:return state
        time.sleep(.2)
    raise AssertionError(state)

if __name__=="__main__":
    assert run("--status")=="Stopped"
    p=subprocess.Popen([str(exe),"--internal-worker","tests","--windowed","--mode","2030s"],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    try:
        time.sleep(2)
        assert p.poll() is None,p.communicate()
        w=user.FindWindowW("Claire.AcidWarp2030.View.1","AcidWarp 2030")
        assert w
        start=bounds(w)
        ctrl,actions=menu_actions(w)
        assert "Enhanced color (NumPad +)" in actions
        assert "Smooth gradient test" in actions
        def command(name):
            user.SendMessageW(ctrl,0x111,actions[name],0)
            time.sleep(.2)
        state=read_status()
        assert "HDR scRGB FP16" in state and "nits=3000" in state
        original_pattern=re.search(r"pattern=(-?\d+)",state).group(1)
        key(w,0x6b)
        assert "enhanced=0" in run("--status")
        key(w,0x6b)
        assert "enhanced=1" in run("--status")
        assert re.search(r"pattern=(-?\d+)",run("--status")).group(1)==original_pattern
        # Test the actual menu action shared by the modifier shortcut.
        command("Original / Enhanced comparison")
        assert "split=1" in run("--status")
        client=W.RECT();user.GetClientRect(w,ctypes.byref(client))
        x=client.right//3;loc=(client.bottom//2<<16)|x
        user.SendMessageW(w,0x201,1,loc)
        user.SendMessageW(w,0x200,1,loc)
        user.SendMessageW(w,0x202,0,loc)
        assert .30<float(re.search(r"divider=([\d.]+)",run("--status")).group(1))<.36
        command("Smooth gradient test")
        assert "gradient=1" in run("--status")
        capture=max((exe.parent/"build").glob("capture-*/CaptureTest.exe"),key=lambda p:p.stat().st_mtime)
        image=exe.parent/"tests/reports/hdr-comparison-1.6.0.bmp"
        subprocess.run([str(capture),str(image)],check=True,timeout=8)
        from PIL import Image
        Image.open(image).convert("RGB").save(image.with_suffix(".png"))
        command("Smooth gradient test")
        command("Original / Enhanced comparison")
        key(w,13,True);time.sleep(2)
        read_status()
        assert "fullscreen" in run("--status")
        key(w,13,True);time.sleep(.3)
        assert bounds(w)==start
        # Check every intermediate mode uploads the profile's real texture size.
        for mode,width,height in [("2000s",1024,760),("2010s",1280,720),("2020s",1920,1080)]:
            run("--mode",mode)
            print(wait_field(width,height),flush=True)
        run("--mode","2030s")
        command("Toggle high-precision output (Ctrl+T)")
        time.sleep(.5)
        assert "8-bit SDR" in run("--status")
        command("Toggle high-precision output (Ctrl+T)")
        time.sleep(.5)
        assert "HDR scRGB FP16" in run("--status")
        # All three independent wallpapers retain the selected processing mode.
        run("--wallpaper");time.sleep(3)
        state=read_status();assert "wallpaper" in state and len(state.splitlines())==4
        assert "HDR scRGB FP16" in state and "scRGB FP16 SDR" in state
        run("--windowed");time.sleep(.3)
        assert bounds(w)==start
        print("PASS: NumPad+, split drag, gradient capture, context menu, profile fields, fullscreen, precision fallback and mixed HDR/SDR wallpaper")
    finally:
        if p.poll() is None:run("--quit");p.wait(timeout=15)
        assert p.returncode==0,p.communicate()
