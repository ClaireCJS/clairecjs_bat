"""Exercise ANSiWarp in a disposable hidden console using delivered input events."""
import ctypes as c
from ctypes import wintypes as W
import contextlib,pathlib,re,subprocess,sys,time
from console_help import snapshot,Input,Key,k,u
root=pathlib.Path(__file__).resolve().parents[1]
class Mouse(c.Structure):
    _fields_=[("position",W._COORD),("buttons",W.DWORD),("state",W.DWORD),("flags",W.DWORD)]
def probe(exe):
    before=snapshot()
    input_handle=k.GetStdHandle(-10)
    old_mode=W.DWORD();assert k.GetConsoleMode(W.HANDLE(input_handle),c.byref(old_mode))
    def send(vk,char="\0",state=0):
        event=Input();event.type=1;event.event.key=Key(True,1,vk,0,char,state);count=W.DWORD()
        assert k.WriteConsoleInputW(W.HANDLE(input_handle),c.byref(event),1,c.byref(count))
        time.sleep(.30)
    def text():return snapshot()[0]
    # No GUI window should be created; an existing GUI can keep running independently.
    ini=pathlib.Path(exe).with_suffix(".ini")
    ini_before=ini.read_bytes() if ini.exists() else None
    process=subprocess.Popen([exe,"--ansi","--mode","2030s","--nits","1500"],creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
    try:
        time.sleep(.8);first=text()
        assert "ANSIWARP" in first and "2030s mode" in first,first
        time.sleep(.4);assert text()!=first,"Warp did not animate"
        assert sum(ch in "\u2580\u2588" for ch in first)>snapshot()[1]*snapshot()[2]//3
        print("PASS real pattern fills terminal and animates",flush=True)
        send(18,state=2);send(44,state=2);assert process.poll() is None
        send(81,"q");assert "Quit ANSiWarp?" in text()
        send(78,"n");assert process.poll() is None and "Quit cancelled" in text()
        send(112);assert "ANSIWARP KEYS" in text()
        send(112);send(115)
        match=re.search(r"Pattern (-?\d+)  Palette (\d+)",text());assert match,text()
        old_pattern,old_palette=map(int,match.groups())
        old_palette=(old_palette-1)%8+1  # Random special family normalizes into the eight cycle families.
        send(67,"c")
        match=re.search(r"Pattern (-?\d+)  Palette (\d+)",text())
        assert int(match[2])==old_palette%8+1
        send(67,"C",16)
        assert "Palette "+str(old_palette) in text()
        send(39);assert "Palette step 50 ms" in text()
        send(37);send(187,"=");assert "18.2 Hz" in text()
        send(38);assert "Pattern duration 25 seconds" in text()
        send(40);assert "Pattern duration 20 seconds" in text()
        send(79,"o");assert "1990s mode" in text()
        send(79,"o",2);assert "2000s mode" in text()
        send(86,"v");assert "Vivid grayscale palettes on" in text()
        send(86,"v");assert "Vivid grayscale palettes off" in text()
        send(78,"n",10);assert "Target 3000 nits" in text()
        send(78,"n",10);assert "Target 600 nits" in text()
        send(78,"n",10);assert "Target 1500 nits" in text()
        send(78,"n",2);assert "Target 3000 nits" in text()
        send(78,"n",2);assert "Target 1500 nits" in text()
        send(39,state=10);assert "Warp center 0.525000" in text()
        send(107,state=10);assert "size 1.100000" in text()
        send(36,state=10);assert "size 1.000000" in text()
        send(84,"t",10);assert "Split on" in text()
        mouse=Mouse(W._COORD(20,10),1,0,1)
        event=Input();event.type=2
        c.memmove(c.byref(event.event),c.byref(mouse),c.sizeof(mouse));count=W.DWORD()
        assert k.WriteConsoleInputW(W.HANDLE(input_handle),c.byref(event),1,c.byref(count))
        time.sleep(.2);assert "drag divider" in text()
        send(116);assert "FPS /" in text()
        send(32," ");time.sleep(3.2)
        match=re.search(r"Pattern (-?\d+)  Palette (\d+)",text());assert match and int(match[1])!=old_pattern,text()
        send(8);time.sleep(3.2)
        match=re.search(r"Pattern (-?\d+)  Palette (\d+)",text())
        assert match and int(match[1])==old_pattern,"ANSI Backspace did not restore previous pattern"
        print("PASS palettes, vivid gray, speed, duration, eras, nits cycles, geometry, comparison, FPS, pattern fade and Backspace",flush=True)
        handle=k.CreateFileW("CONOUT$",0xc0000000,3,None,3,0,None)
        tiny=W.SMALL_RECT(0,0,0,0);assert k.SetConsoleWindowInfo(W.HANDLE(handle),True,c.byref(tiny))
        assert k.SetConsoleScreenBufferSize(W.HANDLE(handle),W._COORD(90,25))
        window=W.SMALL_RECT(0,0,89,24);assert k.SetConsoleWindowInfo(W.HANDLE(handle),True,c.byref(window))
        k.CloseHandle(handle);time.sleep(.3)
        assert snapshot()[1:]==(90,25) and "ANSIWARP" in text()
        send(81,"q");send(89,"y")
        assert process.wait(timeout=5)==0
        assert snapshot()==before,"Original screen not restored"
        restored=W.DWORD();assert k.GetConsoleMode(W.HANDLE(input_handle),c.byref(restored))
        assert restored.value==old_mode.value,"Input mode not restored"
        print("PASS resize, quit confirmation, original screen and input restoration",flush=True)
    finally:
        if process.poll() is None:
            k.GenerateConsoleCtrlEvent(1,process.pid);process.wait(timeout=10)
    assert (ini.read_bytes() if ini.exists() else None)==ini_before
    for signal in (1,0):
        assert k.SetConsoleCtrlHandler(None,True)
        child=subprocess.Popen([exe,"--ansi"],creationflags=subprocess.CREATE_NEW_PROCESS_GROUP)
        try:
            time.sleep(.7)
            assert k.GenerateConsoleCtrlEvent(signal,child.pid if signal else 0)
            assert child.wait(timeout=5)==0
            assert snapshot()==before
        finally:
            if child.poll() is None:
                k.GenerateConsoleCtrlEvent(1,child.pid);child.wait(timeout=5)
    print("PASS Ctrl+Break and Ctrl+C exit cleanly; no INI changes",flush=True)
if __name__=="__main__":
    if "--probe" in sys.argv:
        u.ShowWindow(k.GetConsoleWindow(),0)
        exe=sys.argv[-2];report=pathlib.Path(sys.argv[-1])
        with report.open("x",encoding="utf-8") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
            try:probe(exe)
            except Exception:
                import traceback;traceback.print_exc();raise SystemExit(1)
    else:
        exe=sys.argv[1] if len(sys.argv)>1 else str(root/"AcidWarp2030.exe")
        report=root/"tests/reports/ansi-warp-1.14.0.txt";i=0
        while report.exists():
            i+=1;report=root/f"tests/reports/ansi-warp-1.14.0 ({i}).txt"
        startup=subprocess.STARTUPINFO();startup.dwFlags=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
        result=subprocess.run([sys.executable,"-B",__file__,"--probe",exe,str(report)],startupinfo=startup,creationflags=subprocess.CREATE_NEW_CONSOLE,timeout=35)
        print(report.read_text(encoding="utf-8").encode("ascii","backslashreplace").decode());raise SystemExit(result.returncode)
