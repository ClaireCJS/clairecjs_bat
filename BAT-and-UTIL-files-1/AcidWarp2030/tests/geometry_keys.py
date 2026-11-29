"""Exercise actual Ctrl+Alt combinations without injecting keys into other apps."""
import ctypes,time,subprocess
from ctypes import wintypes as W
from smoke import exe,run,user
from hdr_integration import menu_actions
assert run("--status")=="Stopped"
p=subprocess.Popen([str(exe),"--internal-worker","tests","--windowed"],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
try:
    time.sleep(1.5)
    w=user.FindWindowW("Claire.AcidWarp2030.View.1","AcidWarp 2030")
    ctrl,actions=menu_actions(w)
    def reset():user.SendMessageW(ctrl,0x111,actions["Restore original center and size"],0)
    def modified_key(vk,expected=None,menu=False):
        caller=ctypes.windll.kernel32.GetCurrentThreadId()
        target=user.GetWindowThreadProcessId(w,None)
        msg=W.MSG();user.PeekMessageW(ctypes.byref(msg),None,0,0,0)
        assert user.AttachThreadInput(caller,target,True)
        original=(ctypes.c_ubyte*256)();assert user.GetKeyboardState(original)
        flags=type(original).from_buffer_copy(original)
        for code in (0x11,0xa2,0x12,0xa4):flags[code]=0x80
        try:
            deadline=time.monotonic()+2
            while True:
                assert user.SetKeyboardState(flags)
                if menu:
                    user.PostMessageW(w,0x104,vk,1|(1<<29));time.sleep(.1)
                    popup=user.FindWindowW("#32768",None)
                    if popup:
                        root=user.SendMessageW(popup,0x1e1,0,0)
                        assert user.GetMenuItemCount(root)==4
                        user.SendMessageW(ctrl,0x1f,0,0);break
                else:
                    user.SendMessageW(w,0x104,vk,1|(1<<29))
                    if expected in run("--status"):break
                if time.monotonic()>=deadline:raise AssertionError((vk,run("--status")))
        finally:
            user.SetKeyboardState(original);user.AttachThreadInput(caller,target,False)
    modified_key(ord("S"),menu=True)
    for vk in (0x27,0x66):
        reset();modified_key(vk,"center_x=0.525")
    for vk in (0x25,0x64):
        reset();modified_key(vk,"center_x=0.475")
    for vk in (0x26,0x68):
        reset();modified_key(vk,"center_y=0.475")
    for vk in (0x28,0x62):
        reset();modified_key(vk,"center_y=0.525")
    for vk in (0x6b,0xbb):
        reset();modified_key(vk,"scale=1.1")
    for vk in (0x6d,0xbd):
        reset();modified_key(vk,"scale=0.909")
    modified_key(0x24,"center_x=0.5 center_y=0.5 scale=1")
    modified_key(0x6b,"scale=1.1")
    modified_key(0x65,"center_x=0.5 center_y=0.5 scale=1")
    print("PASS: Ctrl+Alt+S, both arrow sets, both +/- sets and Home/keypad5 resets")
finally:
    if 'ctrl' in globals():
        user.PostMessageW(ctrl,0x1f,0,0)
        reset()
    if p.poll() is None:run("--quit");p.wait(timeout=20)
