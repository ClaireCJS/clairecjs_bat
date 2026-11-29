"""Check the running Windows keyboard and notification-area controls."""
import ctypes
from ctypes import wintypes as W
import re
import subprocess
import time
from smoke import exe, run, user

def state():
    return tuple(map(int, re.search(r"palette_step_ms=(\d+) pattern_hold_s=(\d+)",run("--status")).groups()))

def keyboard(w):
    def key(code,alt=False):
        user.SendMessageW(w,0x104 if alt else 0x100,code,1|(int(alt)<<29))
    key(0x27);key(0x26);assert state()==(50,25)
    key(0x25);key(0x28);assert state()==(55,20)
    key(0x26)
    for code,alt,ctrl in [(0x65,0,0),(0x0c,0,0),(0xbb,0,0),(0x70,0,1),(0x70,1,0),(0x70,1,1)]:
        key(0x27)
        if ctrl:
            caller=ctypes.windll.kernel32.GetCurrentThreadId()
            target=user.GetWindowThreadProcessId(w,None)
            msg=W.MSG();user.PeekMessageW(ctypes.byref(msg),None,0,0,0)
            assert user.AttachThreadInput(caller,target,True)
            original=(ctypes.c_ubyte*256)()
            assert user.GetKeyboardState(original)
            modified=type(original).from_buffer_copy(original)
            modified[0x11]=modified[0xa2]=0x80
            try:
                deadline=time.monotonic()+2
                while True:
                    assert user.SetKeyboardState(modified)
                    key(code,alt)
                    if state()==(55,25) or time.monotonic()>=deadline: break
            finally:
                user.SetKeyboardState(original)
                user.AttachThreadInput(caller,target,False)
        else: key(code,alt)
        assert state()==(55,25),(code,alt,ctrl,state())
    print("PASS: arrow controls and all speed resets, including keypad 5 with Num Lock off",flush=True)

def tray(controller,pid,selection="Slower palette"):
    from hdr_integration import menu_actions
    w=user.FindWindowW("Claire.AcidWarp2030.View.1","AcidWarp 2030")
    ctrl,actions=menu_actions(w)
    assert ctrl==controller and selection in actions
    user.SendMessageW(ctrl,0x111,actions[selection],0)
    if selection=="Slower palette": assert state()==(60,25)
    print("PASS: categorized menu command",selection)


if __name__=="__main__":
    assert run("--status")=="Stopped"
    p=subprocess.Popen([str(exe),"--internal-worker","tests","--windowed"],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    c=0
    try:
        time.sleep(1.3)
        w=user.FindWindowW("Claire.AcidWarp2030.View.1","AcidWarp 2030")
        c=user.FindWindowW("Claire.AcidWarp2030.Controller.1",None)
        assert w and c
        keyboard(w)
        tray(c,p.pid)
    finally:
        if c:user.PostMessageW(c,0x1f,0,0)
        if p.poll() is None:
            user.SendMessageW(w,0x100,0xbb,1)
            user.SendMessageW(w,0x100,0x28,1)
            run("--quit");p.wait(timeout=10)
