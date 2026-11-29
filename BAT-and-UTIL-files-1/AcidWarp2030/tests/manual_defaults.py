"""Check explicit duration and spanning-center defaults and fullscreen semantics."""
import configparser
import subprocess
import time
from smoke import exe,run,user
from hdr_integration import menu_actions
def config():
    c=configparser.ConfigParser()
    c.read(exe.with_suffix(".ini"));return c
def launch():
    p=subprocess.Popen([str(exe),"--internal-worker","tests","--windowed"],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    time.sleep(1.3)
    assert p.poll() is None,p.communicate()
    w=user.FindWindowW("Claire.AcidWarp2030.View.1","AcidWarp 2030")
    ctrl,actions=menu_actions(w)
    return p,w,ctrl,actions
def cmd(ctrl,actions,name):
    user.SendMessageW(ctrl,0x111,actions[name],0);time.sleep(.1)
assert run("--status")=="Stopped"
assert config().getint("Animation","PatternHoldSeconds")==20
p=None
try:
    p,w,ctrl,actions=launch()
    user.SendMessageW(w,0x100,0x26,1)
    assert "pattern_hold_s=25" in run("--status")
    assert config().getint("Animation","PatternHoldSeconds")==20
    cmd(ctrl,actions,"Save current pattern duration as default")
    assert config().getint("Animation","PatternHoldSeconds")==25
    original_full=config().get("MultiMonitor","Fullscreen")
    cmd(ctrl,actions,"One warp across all screens")
    assert config().get("MultiMonitor","Fullscreen")==original_full
    center_name=run("--status").split("center_profile=")[1].split()[0]
    cmd(ctrl,actions,"Move right")
    assert "center_x=0.525" in run("--status")
    assert config().getfloat(center_name,"CenterX",fallback=.5)==.5
    assert config().getfloat("Warp","CenterX")==.5
    cmd(ctrl,actions,"Save spanning center for this monitor arrangement")
    assert config().getfloat(center_name,"CenterX")==.525
    run("--quit");assert p.wait(timeout=12)==0
    p,w,ctrl,actions=launch()
    s=run("--status")
    assert "pattern_hold_s=25" in s and "center_x=0.525" in s
    run("--mode","2010s")
    run("--wallpaper");time.sleep(.3)
    assert f"center_profile={center_name}" in run("--status") and "center_x=0.525" in run("--status")
    run("--fullscreen");time.sleep(.3)
    assert f"center_profile={center_name}" in run("--status") and "center_x=0.525" in run("--status")
    cmd(ctrl,actions,"Use this layout on all monitors in fullscreen")
    assert len(run("--status").splitlines())==4
    cmd(ctrl,actions,"Use this layout on all monitors in fullscreen")
    assert len(run("--status").splitlines())==2
    run("--windowed")
    cmd(ctrl,actions,"Same warp on all screens")
    assert "center_x=0.5" in run("--status")
    cmd(ctrl,actions,"One warp across all screens")
    assert "center_x=0.525" in run("--status")
    cmd(ctrl,actions,"Restore original center and size")
    assert config().getfloat(center_name,"CenterX")==.525
    print("PASS: duration and spanning center require explicit saves; saved center restores only for its spanning profile; layout selection leaves fullscreen checkbox alone")
finally:
    if p and p.poll() is None:
        cmd(ctrl,actions,"Restore original center and size")
        if "layout=Span" in run("--status"):cmd(ctrl,actions,"Save spanning center for this monitor arrangement")
        while "pattern_hold_s=20" not in run("--status"):user.SendMessageW(w,0x100,0x28,1)
        cmd(ctrl,actions,"Save current pattern duration as default")
        cmd(ctrl,actions,"Different warps on each screen")
        run("--quit");p.wait(timeout=12)
