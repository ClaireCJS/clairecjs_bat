"""Run on an interactive Windows desktop with no AcidWarp2030 instance active."""
import concurrent.futures
import ctypes
from ctypes import wintypes
import pathlib
import re
import subprocess
import time
import winreg

exe = pathlib.Path(__file__).resolve().parents[1] / "AcidWarp2030.exe"
user = ctypes.windll.user32
user.SetProcessDpiAwarenessContext(ctypes.c_void_p(-4))
def run(*args):
    result = subprocess.run([str(exe), *args], capture_output=True, timeout=20)
    output = (result.stdout + result.stderr).decode(errors="replace").strip()
    if result.returncode:
        raise RuntimeError(output)
    return output

def snapshot(label):
    data = run("--status")
    print(label, data, flush=True)
    return data

def bounds(w):
    r = wintypes.RECT()
    assert user.GetWindowRect(w, ctypes.byref(r))
    return (r.left,r.top,r.right,r.bottom)

def key(w, code, alt=False):
    assert user.PostMessageW(w, 0x104 if alt else 0x100, code, 1|(1<<29 if alt else 0))
    time.sleep(.65)

def test():
    assert run("--status") == "Stopped", "Close the current instance before running the test."
    print(run("--help").splitlines()[0],flush=True)
    proc = subprocess.Popen([str(exe),"--internal-worker","tests","--mode","2030s","--windowed"],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    try:
        for _ in range(70):
            w=user.FindWindowW("Claire.AcidWarp2030.View.1","AcidWarp 2030")
            if w or proc.poll() is not None: break
            time.sleep(.1)
        if not w: raise RuntimeError("Startup: "+str(proc.poll())+" "+str(proc.stdout.read() if proc.poll() is not None else "timeout"))
        time.sleep(1)
        windowed=bounds(w)
        original=user.GetSystemMetrics(0),user.GetSystemMetrics(1)
        s=snapshot("Windowed");assert "2030s windowed" in s
        key(w,13,True)
        time.sleep(2)
        s=snapshot("Alt+Enter")
        assert "fullscreen" in s
        assert original==(user.GetSystemMetrics(0),user.GetSystemMetrics(1))
        probes=list((exe.parent/"build").glob("capture-*/CaptureTest.exe"))
        if not probes: raise RuntimeError("Build the window capture probe using build/tools/BuildCapture.bat")
        subprocess.run([str(max(probes,key=lambda p:p.stat().st_mtime))],check=True,timeout=12)
        mon=user.MonitorFromWindow(w,2)
        class Monitor(ctypes.Structure):
            _fields_=[("size",wintypes.DWORD),("rect",wintypes.RECT),("work",wintypes.RECT),("flags",wintypes.DWORD)]
        m=Monitor();m.size=ctypes.sizeof(m);assert user.GetMonitorInfoW(mon,ctypes.byref(m))
        assert bounds(w)==(m.rect.left,m.rect.top,m.rect.right,m.rect.bottom)
        gen=re.search(r'generation=(\d+)',s).group(1)
        key(w,ord('O'));s=snapshot("O");assert "1990s fullscreen" in s and "generation="+gen+" " in s and "overlay=1" in s
        key(w,32);assert "fading=1" in snapshot("Space")
        time.sleep(2.7);s=snapshot("Space finished");assert "fading=0" in s and "generation="+str(int(gen)+1)+" " in s
        with concurrent.futures.ThreadPoolExecutor(5) as pool:
            assert all(v=="OK" for v in pool.map(lambda _:run("--switch-to-fullscreen"),range(5)))
        key(w,13,True);assert bounds(w)==windowed
        run("--mode","2030s");key(w,ord('D'),True);time.sleep(3)
        s=snapshot("Wallpaper");assert "2030s wallpaper" in s
        ctrl=user.FindWindowW("Claire.AcidWarp2030.Controller.1",None)
        user.PostMessageW(ctrl,user.RegisterWindowMessageW("TaskbarCreated"),0,0)
        time.sleep(2);assert "wallpaper" in snapshot("Explorer reattachment notification")
        run("--windowed");assert bounds(w)==windowed
        run("--pause");assert "paused=1" in run("--status");run("--resume")
        print("PASS",flush=True)
    finally:
        if proc.poll() is None:
            run("--quit");proc.wait(timeout=12)
        assert proc.returncode==0,proc.stdout.read()
def defaults_and_start_race():
    path=r"Software\ClaireCJS\AcidWarp2030"
    values={}
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,path) as key:
            for name in ("Modern","Fullscreen"):
                try: values[name]=winreg.QueryValueEx(key,name)
                except FileNotFoundError: pass
    except FileNotFoundError: pass
    try:
        assert run("--set-default-mode","1990s","--set-default-fullscreen","off")=="OK"
        assert run("--status")=="Stopped"
        workers=[subprocess.Popen([str(exe),"--internal-worker","tests", "--windowed"],stdout=subprocess.PIPE,stderr=subprocess.STDOUT) for _ in range(2)]
        time.sleep(2)
        assert sum(p.poll() is None for p in workers)==1
        state=snapshot("Cold start race and saved era")
        assert "1990s windowed pattern=-1 " in state
        run("--quit")
        for p in workers: assert p.wait(timeout=10)==0
        run("--set-default-mode","2030s","--set-default-fullscreen","on")
        p=subprocess.Popen([str(exe),"--internal-worker","tests"], stdout=subprocess.PIPE, stderr=subprocess.STDOUT)
        time.sleep(1.5)
        assert "2030s fullscreen" in snapshot("Saved fullscreen on bare launch")
        run("--quit");assert p.wait(timeout=10)==0
    finally:
        if run("--status")!="Stopped": run("--quit")
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,path,0,winreg.KEY_SET_VALUE) as key:
            for name in ("Modern","Fullscreen"):
                if name in values:
                    data,kind=values[name];winreg.SetValueEx(key,name,0,kind,data)
                else:
                    try:winreg.DeleteValue(key,name)
                    except FileNotFoundError:pass
if __name__=="__main__":
    test()
    defaults_and_start_race()
    print("ALL TESTS PASSED")
