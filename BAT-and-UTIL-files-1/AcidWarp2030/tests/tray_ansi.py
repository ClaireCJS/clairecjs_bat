"""Exercise tray ANSiWarp launch with a wt.exe stand-in and console fallback."""
import ctypes as c
from ctypes import wintypes as W
import os
import pathlib
import psutil
import subprocess
import sys
import time

root=pathlib.Path(__file__).resolve().parents[1]
exe=root/"AcidWarp2030.exe"
report=root/"tests/reports/tray-ansi-1.14.0.txt"
if report.exists():
    i=1
    while report.with_name(f"{report.stem} ({i}){report.suffix}").exists(): i+=1
    report=report.with_name(f"{report.stem} ({i}){report.suffix}")
log=report.with_suffix(".wt.txt")
user=c.windll.user32
user.FindWindowW.restype=W.HWND
user.GetMenuItemCount.argtypes=[W.HMENU]
user.GetSubMenu.argtypes=[W.HMENU,c.c_int]
user.GetSubMenu.restype=W.HMENU
user.GetMenuItemID.argtypes=[W.HMENU,c.c_int]
user.GetMenuStringW.argtypes=[W.HMENU,c.c_uint,W.LPWSTR,c.c_int,c.c_uint]
user.SendMessageW.restype=c.c_ssize_t
def run(*args):
    p=subprocess.run([str(exe),*args],capture_output=True,text=True,timeout=8,errors="replace")
    if p.returncode:raise RuntimeError((args,p.stdout,p.stderr))
    return p.stdout+p.stderr
def controller():
    for _ in range(50):
        w=user.FindWindowW("Claire.AcidWarp2030.Controller.1",None)
        if w:return w
        time.sleep(.1)
    raise RuntimeError("GUI controller did not start")
def tray_action(ctrl):
    assert user.PostMessageW(ctrl,0x8001,0,0x205) # WM_APP+1, WM_RBUTTONUP
    popup=0
    for _ in range(30):
        popup=user.FindWindowW("#32768",None)
        if popup:break
        time.sleep(.1)
    assert popup,"Tray menu did not appear"
    menu=user.SendMessageW(popup,0x1e1,0,0) # MN_GETHMENU
    assert menu
    ids={}
    def walk(handle):
        for index in range(user.GetMenuItemCount(handle)):
            name=c.create_unicode_buffer(256)
            user.GetMenuStringW(handle,index,name,256,0x400)
            sub=user.GetSubMenu(handle,index)
            if sub:walk(sub)
            else:ids[name.value]=user.GetMenuItemID(handle,index)
    walk(menu)
    user.SendMessageW(ctrl,0x1f,0,0) # WM_CANCELMODE
    key="Launch ANSiWarp (fullscreen terminal)"
    assert key in ids,sorted(ids)
    assert user.PostMessageW(ctrl,0x111,ids[key],0) # WM_COMMAND
def launch_gui(env,mode):
    p=subprocess.Popen([str(exe),"--internal-worker","tests","--windowed","--mode",mode],
                       env=env,stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
    return p,controller()
def close_gui(p):
    try:run("--quit")
    finally:p.wait(timeout=8)
assert run("--status").strip()=="Stopped","Close the existing visualizer before this test"
output=subprocess.check_output([str(root/"build/tools/BuildWtStub.bat")],text=True,timeout=30)
stub=pathlib.Path(output.strip().splitlines()[-1])
assert stub.name.lower()=="wt.exe" and stub.exists()
findings=[]
# A fake wt.exe verifies the Terminal command without requiring Terminal to be installed.
env=os.environ.copy()
env["PATH"]=str(stub.parent)+os.pathsep+env.get("PATH","")
env["ACIDWARP_WT_STUB_LOG"]=str(log)
p,ctrl=launch_gui(env,"2010s")
try:
    tray_action(ctrl)
    for _ in range(40):
        if log.exists():break
        time.sleep(.1)
    assert log.exists(),"wt.exe was not invoked"
    command=log.read_text(encoding="utf-16-le").rstrip("\0")
    assert " -w new -F nt " in command,command
    assert '--title "ANSiWarp"' in command and ' -d "' in command,command
    assert f'"{exe}" --ansi --mode 2010s' in command,command
    assert "2010s windowed" in run("--status")
    findings.append("PASS Windows Terminal command: new fullscreen window, ANSiWarp title, project directory, current decade")
finally:close_gui(p)
# Remove Terminal from PATH to exercise the real new-console fallback.
env=os.environ.copy()
env["PATH"]=os.environ.get("SystemRoot",r"C:\Windows")+r"\System32"+os.pathsep+os.environ.get("SystemRoot",r"C:\Windows")
env.pop("ACIDWARP_WT_STUB_LOG",None)
p,ctrl=launch_gui(env,"2000s")
child=None
try:
    tray_action(ctrl)
    for _ in range(50):
        candidates=[x for x in psutil.Process(p.pid).children() if x.name().lower()=="acidwarp2030.exe"]
        if candidates:
            child=candidates[0];break
        time.sleep(.1)
    assert child,"Separate ANSiWarp process did not start"
    args=child.cmdline()
    assert "--ansi" in args and "--internal-ansi-fullscreen" in args and "2000s" in args,args
    assert child.is_running() and "2000s windowed" in run("--status")
    probe=("import ctypes as c,sys; k=c.windll.kernel32; u=c.windll.user32; "
           "k.FreeConsole(); attached=k.AttachConsole(int(sys.argv[1])); "
           "mode=c.c_uint(); window=k.GetConsoleWindow(); "
           "ok=k.GetConsoleDisplayMode(c.byref(mode)); "
           "print(int(bool(attached)),int(bool(ok)),mode.value,int(bool(u.IsZoomed(window))))")
    display=subprocess.run([sys.executable,"-B","-c",probe,str(child.pid)],capture_output=True,text=True,
                           creationflags=subprocess.CREATE_NO_WINDOW,timeout=5)
    assert display.returncode==0,display.stderr
    attached,queried,mode,zoomed=map(int,display.stdout.split())
    window=user.GetForegroundWindow()
    title=c.create_unicode_buffer(256);user.GetWindowTextW(window,title,256)
    assert (attached and queried and mode&1) or (title.value.lower().endswith("acidwarp2030.exe") and user.IsZoomed(window)),(display.stdout,title.value)
    findings.append("PASS fallback opened an independent fullscreen or maximized ANSiWarp console; GUI remained running")
finally:
    if child and child.is_running():
        child.terminate()
        child.wait(timeout=8)
    close_gui(p)
with report.open("x",encoding="utf-8") as stream:stream.write("\n".join(findings)+"\n")
print("\n".join(findings))
print(report)
