"""Verify that CMD waits for interactive help before executing the next command."""
import contextlib
import ctypes as c
import pathlib
import subprocess
import sys
import time
from console_help import k,u,W,Input,Key,snapshot
root=pathlib.Path(__file__).resolve().parents[1]
report=root/"tests/reports/console-shell-1.8.0 (1).txt"
marker=root/"tests/reports/console-shell-1.8.0.signal2.txt"
def probe():
    assert not marker.exists()
    assert " " not in str(root)
    line=f'{root / "AcidWarp2030.exe"} --help & echo Help returned>{marker}'
    shell=subprocess.Popen(["cmd.exe","/d","/c",line])
    try:
        time.sleep(5.4)
        assert shell.poll() is None and not marker.exists(),"The shell continued while help was active"
        assert "COMMAND LINE" in snapshot()[0]
        event=Input();event.type=1;event.event.key=Key(True,1,32,57," ",0);written=W.DWORD()
        assert k.WriteConsoleInputW(W.HANDLE(k.GetStdHandle(-10)),c.byref(event),1,c.byref(written))
        assert shell.wait(timeout=5)==0 and marker.exists()
        print("PASS: CMD's next command ran only after help was dismissed")
    finally:
        if shell.poll() is None:
            event=Input();event.type=1;event.event.key=Key(True,1,32,57," ",0);written=W.DWORD()
            k.WriteConsoleInputW(W.HANDLE(k.GetStdHandle(-10)),c.byref(event),1,c.byref(written))
            shell.wait(timeout=5)
if "--probe" in sys.argv:
    u.ShowWindow(k.GetConsoleWindow(),0)
    with report.open("x",encoding="utf-8") as f,contextlib.redirect_stdout(f),contextlib.redirect_stderr(f):
        try:probe()
        except Exception:
            import traceback
            traceback.print_exc();raise SystemExit(1)
else:
    startup=subprocess.STARTUPINFO();startup.dwFlags=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
    p=subprocess.run([sys.executable,"-B",__file__,"--probe"],startupinfo=startup,creationflags=subprocess.CREATE_NEW_CONSOLE,timeout=20)
    print(report.read_text(encoding="utf-8"));raise SystemExit(p.returncode)
