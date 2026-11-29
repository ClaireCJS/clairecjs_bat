"""Remove only our own test wallpaper window and verify that the app reattaches."""
from smoke import exe, run, snapshot, user
import ctypes
from ctypes import wintypes
import subprocess
import time

def wallpaper_children(pid):
    result=[]
    callback=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    @callback
    def visit(w,_):
        child_pid=wintypes.DWORD()
        user.GetWindowThreadProcessId(w,ctypes.byref(child_pid))
        if child_pid.value==pid and user.IsWindowVisible(w):
            name=ctypes.create_unicode_buffer(128)
            user.GetWindowTextW(w,name,128)
            if name.value=="AcidWarp wallpaper":result.append(w)
        return True
    @callback
    def top(w,_):
        user.EnumChildWindows(w,visit,0)
        return True
    user.EnumWindows(top,0)
    return set(result)

if __name__=="__main__":
    assert run("--status")=="Stopped"
    p=subprocess.Popen([str(exe),"--internal-worker","tests","--wallpaper"],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    try:
        time.sleep(2)
        initial=wallpaper_children(p.pid)
        assert initial
        lost=next(iter(initial))
        assert user.PostMessageW(lost,0x10,0,0)
        time.sleep(3)
        recovered=wallpaper_children(p.pid)
        assert lost not in recovered and len(initial)==len(recovered)
        print("Recovered",len(recovered),"visible wallpaper windows after losing one")
        snapshot("Recovered wallpaper")
    finally:
        run("--quit")
        assert p.wait(timeout=10)==0
