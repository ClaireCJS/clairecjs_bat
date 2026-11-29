"""Live monitor layout, geometry persistence and shared-clock regression test."""
import ctypes
from ctypes import wintypes as W
import re
import subprocess
import time
from smoke import exe,run,user,bounds
from hdr_integration import menu_actions

def state():
    result=run("--status")
    print(result,flush=True)
    return result

def command(ctrl,actions,label):
    user.SendMessageW(ctrl,0x111,actions[label],0)
    time.sleep(.25)

if __name__=="__main__":
    assert run("--status")=="Stopped"
    p=subprocess.Popen([str(exe),"--internal-worker","tests","--windowed"],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    ctrl=0
    try:
        time.sleep(2)
        if p.poll() is not None:raise RuntimeError(p.communicate())
        w=user.FindWindowW("Claire.AcidWarp2030.View.1","AcidWarp 2030")
        original=bounds(w)
        ctrl,actions=menu_actions(w)
        assert all(label in actions for label in ("Same warp on all screens","One warp across all screens","Different warps on each screen"))
        run("--wallpaper");time.sleep(2)
        for label,layout in [("Same warp on all screens","Same"),("One warp across all screens","Span"),("Different warps on each screen","Different")]:
            command(ctrl,actions,label)
            time.sleep(2)
            s=state();assert f"layout={layout}" in s and len(s.splitlines())==4
            seeds=re.findall(r"seed=(\d+)",s)
            if layout!="Different":assert len(set(seeds))==1
            else:assert len(set(seeds))==3
            if layout=="Span":
                canvases=re.findall(r"canvas=(\d+x\d+)",s)
                assert len(set(canvases))==1
                assert len(set(re.findall(r"offset=(-?\d+,-?\d+)",s)))==3
        command(ctrl,actions,"Move right");command(ctrl,actions,"Grow warp")
        assert "center_x=0.525" in run("--status")
        ini=exe.with_suffix(".ini")
        text=ini.read_text();assert "CenterX = 0.525" in text and "Scale = 1.100" in text
        run("--quit");assert p.wait(timeout=25)==0
        p=subprocess.Popen([str(exe),"--internal-worker","tests","--windowed"],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
        time.sleep(1.5);s=state()
        assert "center_x=0.525" in s and "scale=1.1" in s
        w=user.FindWindowW("Claire.AcidWarp2030.View.1","AcidWarp 2030")
        ctrl,actions=menu_actions(w)
        command(ctrl,actions,"Restore original center and size")
        assert "center_x=0.5 center_y=0.5 scale=1" in run("--status")
        # Exercise shared layout in normal fullscreen as well as wallpaper.
        run("--fullscreen")
        command(ctrl,actions,"Same warp on all screens")
        command(ctrl,actions,"Use this layout on all monitors in fullscreen")
        s=state();assert len(s.splitlines())==4 and "fullscreen" in s
        run("--windowed")
        assert len(run("--status").splitlines())==2
        print("PASS: shared scene/seed, independent scenes, spanning canvas, INI persistence, reset, multi-screen fullscreen and restoration")
    finally:
        if ctrl:user.PostMessageW(ctrl,0x1f,0,0)
        if p.poll() is None:
            try:
                command(ctrl,actions,"Different warps on each screen")
                command(ctrl,actions,"Restore original center and size")
            finally:run("--quit");p.wait(timeout=25)
