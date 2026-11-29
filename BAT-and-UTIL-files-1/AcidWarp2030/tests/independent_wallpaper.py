"""Exercise focused Alt+D, per-monitor scenes and the actual tray return action."""
from controls import tray
from wallpaper_recovery import wallpaper_children
from smoke import exe,run,user,key,bounds
import re
import subprocess
import time

def displays():
    status=run("--status")
    assert "wallpaper" in status
    return {line.split()[0]:tuple(map(int,re.search(r"pattern=(-?\d+) generation=(\d+) seed=(\d+)",line).groups()))
            for line in status.splitlines()[1:]}

if __name__=="__main__":
    assert run("--status")=="Stopped"
    p=subprocess.Popen([str(exe),"--internal-worker","tests","--windowed","--mode","1990s"],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    try:
        time.sleep(1)
        w=user.FindWindowW("Claire.AcidWarp2030.View.1","AcidWarp 2030")
        c=user.FindWindowW("Claire.AcidWarp2030.Controller.1",None)
        rectangle=bounds(w)
        key(w,13,True)
        key(w,ord("D"),True)
        run("--pause")
        initial=displays()
        assert initial and len(set(v[0] for v in initial.values()))==len(initial)
        print("Distinct monitor patterns and seeds:",initial,flush=True)
        user.PostMessageW(c,0x312,1,0)
        time.sleep(.2)
        assert displays()==initial
        run("--next")
        time.sleep(3.3)
        latest=displays()
        assert all(latest[k][1]==v[1]+1 and latest[k][0]!=v[0] for k,v in initial.items())
        user.PostMessageW(c,user.RegisterWindowMessageW("TaskbarCreated"),0,0)
        time.sleep(1)
        assert displays()==latest
        tray(c,p.pid,"Return to windowed")
        assert "1990s windowed" in run("--status")
        assert bounds(w)==rectangle and not wallpaper_children(p.pid)
        print("PASS: per-monitor advance and recovery; tray restored the original window bounds from fullscreen wallpaper")
    finally:
        if c: user.PostMessageW(c,0x1f,0,0)
        run("--quit")
        assert p.wait(timeout=10)==0
