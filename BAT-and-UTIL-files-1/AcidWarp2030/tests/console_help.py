"""Run real console help in a hidden, disposable console and read its screen buffers."""
import ctypes as c
from ctypes import wintypes as W
import contextlib
import os
import pathlib
import subprocess
import sys
import time
u=c.windll.user32
k=c.windll.kernel32
k.GetStdHandle.restype=W.HANDLE
k.CreateFileW.restype=W.HANDLE
k.CreateFileW.argtypes=[W.LPCWSTR,W.DWORD,W.DWORD,W.LPVOID,W.DWORD,W.DWORD,W.HANDLE]
k.CloseHandle.argtypes=[W.HANDLE]
class Info(c.Structure):
    _fields_=[("size",W._COORD),("cursor",W._COORD),("attributes",W.WORD),("window",W.SMALL_RECT),("maximum",W._COORD)]
class Key(c.Structure):
    _fields_=[("down",W.BOOL),("repeat",W.WORD),("key",W.WORD),("scan",W.WORD),("char",W.WCHAR),("state",W.DWORD)]
class Event(c.Union):
    _fields_=[("key",Key),("bytes",c.c_byte*16)]
class Input(c.Structure):
    _fields_=[("type",W.WORD),("event",Event)]
def snapshot():
    handle=k.CreateFileW("CONOUT$",0xc0000000,3,None,3,0,None)
    assert handle and handle!=W.HANDLE(-1).value
    info=Info();assert k.GetConsoleScreenBufferInfo(W.HANDLE(handle),c.byref(info))
    width=info.window.Right-info.window.Left+1;height=info.window.Bottom-info.window.Top+1
    text=c.create_unicode_buffer(info.size.X*info.size.Y+1);count=W.DWORD()
    assert k.ReadConsoleOutputCharacterW(W.HANDLE(handle),text,len(text)-1,W._COORD(0,0),c.byref(count))
    k.CloseHandle(handle)
    return text.value,width,height
def probe():
    exe=os.environ.get("ACIDWARP_TEST_EXE",str(pathlib.Path(__file__).resolve().parents[1]/"AcidWarp2030.exe"))
    before=snapshot()
    started=time.monotonic()
    process=subprocess.Popen([exe,"--help"])
    try:
        time.sleep(.5);first=snapshot()
        time.sleep(1);second=snapshot()
        assert first[0]!=second[0]
        assert sum(ch!=" " for ch in first[0])>first[1]*first[2]//4
        print("Animation filled",first[1],"x",first[2],"cells; moving field confirmed",flush=True)
        time.sleep(max(0,5.4-(time.monotonic()-started)))
        assert "COMMAND LINE" not in snapshot()[0],"Intro ended without input"
        handle=k.GetStdHandle(-10)
        def send(key,char=" ",state=0):
            event=Input();event.type=1;event.event.key=Key(True,1,key,0,char,state);written=W.DWORD()
            assert k.WriteConsoleInputW(W.HANDLE(handle),c.byref(event),1,c.byref(written))
        send(18,"\0",2);send(44,"\0",2)
        time.sleep(.3)
        assert "COMMAND LINE" not in snapshot()[0],"Screenshot modifier advanced intro"
        send(32)
        time.sleep(.3)
        help_screen=snapshot()
        assert process.poll() is None,"Help returned before a key"
        assert "AcidWarp 2030" in help_screen[0] and "COMMAND LINE" in help_screen[0],"Help page missing"
        print("Help still waiting after",round(time.monotonic()-started,1),"seconds; readable text confirmed",flush=True)
        title_before=help_screen[0][:help_screen[1]].find("█")
        send(18,"\0",2);send(44,"\0",2)
        time.sleep(1)
        assert process.poll() is None,"Screenshot keys dismissed help"
        assert snapshot()[0][:help_screen[1]].find("█")!=title_before,"Title did not move"
        event=Input();event.type=1;event.event.key=Key(True,1,32,57," ",0);written=W.DWORD()
        assert k.WriteConsoleInputW(W.HANDLE(handle),c.byref(event),1,c.byref(written))
        assert process.wait(timeout=5)==0
        after=snapshot();assert after[0]==before[0],"Parent screen was not restored"
        print("PASS: indefinite intro, separate help key, screenshot modifiers ignored, moving title and restored parent screen",flush=True)
    finally:
        if process.poll() is None:
            event=Input();event.type=1;event.event.key=Key(True,1,32,57," ",0);written=W.DWORD()
            k.WriteConsoleInputW(W.HANDLE(k.GetStdHandle(-10)),c.byref(event),1,c.byref(written))
            time.sleep(.3)
            k.WriteConsoleInputW(W.HANDLE(k.GetStdHandle(-10)),c.byref(event),1,c.byref(written))
            process.wait(timeout=5)
if __name__=="__main__":
    base=pathlib.Path(__file__).parent/"reports/console-help-1.13.0.txt"
    report=base;i=0
    while report.exists():
        i+=1;report=base.with_name(f"{base.stem} ({i}){base.suffix}")
    if "--probe" in sys.argv:
        u.ShowWindow(k.GetConsoleWindow(),0)
        with report.open("x",encoding="utf-8") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            try:probe()
            except Exception:
                import traceback
                traceback.print_exc();raise SystemExit(1)
    else:
        startup=subprocess.STARTUPINFO()
        startup.dwFlags=subprocess.STARTF_USESHOWWINDOW
        startup.wShowWindow=0
        p=subprocess.run([sys.executable,"-B",__file__,"--probe"],startupinfo=startup,creationflags=subprocess.CREATE_NEW_CONSOLE,timeout=20)
        print(report.read_text(encoding="utf-8"))
        raise SystemExit(p.returncode)
