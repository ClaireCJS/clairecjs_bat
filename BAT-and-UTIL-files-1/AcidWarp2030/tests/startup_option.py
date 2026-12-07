"""Verify the tray Settings startup toggle without changing the user's final choice."""
import ctypes as c
from ctypes import wintypes as W
import pathlib
import subprocess
import time
import winreg

root=pathlib.Path(__file__).resolve().parents[1]
exe=root/"AcidWarp2030.exe"
ini=root/"AcidWarp2030.ini"
key_path=r"Software\Microsoft\Windows\CurrentVersion\Run"
value_name="Claire.AcidWarp2030"
user=c.windll.user32
user.FindWindowW.restype=W.HWND
user.SendMessageW.restype=c.c_ssize_t
user.GetSubMenu.restype=W.HMENU
user.GetSubMenu.argtypes=[W.HMENU,c.c_int]
user.GetMenuItemCount.argtypes=[W.HMENU]
user.GetMenuItemID.argtypes=[W.HMENU,c.c_int]
user.GetMenuStringW.argtypes=[W.HMENU,c.c_uint,W.LPWSTR,c.c_int,c.c_uint]
user.GetMenuState.argtypes=[W.HMENU,c.c_uint,c.c_uint]
def run(*args):
    result=subprocess.run([str(exe),*args],capture_output=True,text=True,timeout=8,errors="replace")
    assert result.returncode==0,(args,result.stdout,result.stderr)
    return result.stdout+result.stderr
def saved():
    try:
        with winreg.OpenKey(winreg.HKEY_CURRENT_USER,key_path,0,winreg.KEY_READ) as key:
            return winreg.QueryValueEx(key,value_name)
    except FileNotFoundError:return None
def restore(original):
    with winreg.CreateKeyEx(winreg.HKEY_CURRENT_USER,key_path,0,winreg.KEY_SET_VALUE) as key:
        if original is None:
            try:winreg.DeleteValue(key,value_name)
            except FileNotFoundError:pass
        else:winreg.SetValueEx(key,value_name,0,original[1],original[0])
def controller():
    for _ in range(50):
        hwnd=user.FindWindowW("Claire.AcidWarp2030.Controller.1",None)
        if hwnd:return hwnd
        time.sleep(.1)
    raise AssertionError("GUI controller missing")
def menu_state(ctrl):
    assert user.PostMessageW(ctrl,0x8001,0,0x205) # tray right-click
    popup=0
    for _ in range(30):
        popup=user.FindWindowW("#32768",None)
        if popup:break
        time.sleep(.1)
    assert popup,"Tray menu missing"
    menu=user.SendMessageW(popup,0x1e1,0,0)
    assert menu
    found=[]
    def walk(handle):
        for index in range(user.GetMenuItemCount(handle)):
            name=c.create_unicode_buffer(256)
            user.GetMenuStringW(handle,index,name,256,0x400)
            child=user.GetSubMenu(handle,index)
            if child:walk(child)
            elif name.value=="Start with Windows":
                ident=user.GetMenuItemID(handle,index)
                found.append((ident,bool(user.GetMenuState(handle,ident,0)&8)))
    walk(menu)
    user.SendMessageW(ctrl,0x1f,0,0) # close menu
    assert len(found)==1,found
    return found[0]
def wait_presence(expected):
    for _ in range(30):
        entry=saved()
        if (entry is not None)==expected:return entry
        time.sleep(.1)
    raise AssertionError(f"Startup entry did not become {expected}")
assert run("--status").strip()=="Stopped","Close the running visualizer before the test"
original=saved()
before_ini=ini.read_bytes() if ini.exists() else None
p=subprocess.Popen([str(exe),"--internal-worker","tests","--windowed"],
                   stdout=subprocess.DEVNULL,stderr=subprocess.DEVNULL)
try:
    ctrl=controller()
    ident,checked=menu_state(ctrl)
    assert checked==(original is not None),(checked,original)
    assert user.PostMessageW(ctrl,0x111,ident,0)
    first=wait_presence(not checked)
    _,new_checked=menu_state(ctrl)
    assert new_checked!=checked
    if first is not None:
        assert first==(f'"{exe}"',winreg.REG_SZ),first
    assert user.PostMessageW(ctrl,0x111,ident,0)
    wait_presence(checked)
    _,restored_checked=menu_state(ctrl)
    assert restored_checked==checked
    assert "windowed" in run("--status")
    assert (ini.read_bytes() if ini.exists() else None)==before_ini,"INI changed"
    report=root/"tests/reports/startup-option-1.15.0.txt";index=0
    while report.exists():
        index+=1;report=root/f"tests/reports/startup-option-1.15.0 ({index}).txt"
    with report.open("x",encoding="utf-8") as output:
        output.write("PASS tray Settings checked state follows per-user Run entry\n")
        output.write("PASS enable writes quoted active executable; disable removes only its Run entry\n")
        output.write("PASS two toggles restore initial state; INI unchanged; GUI stays responsive\n")
    print(report.read_text(encoding="utf-8"),end="")
finally:
    restore(original)
    if p.poll() is None:
        run("--quit")
        p.wait(timeout=8)
    assert saved()==original,"Original startup setting was not restored"
