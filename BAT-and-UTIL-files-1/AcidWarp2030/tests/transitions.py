"""Exercise the real settings dialog in an isolated copy, preserving user defaults."""
import configparser,ctypes as c,pathlib,re,subprocess,time,contextlib
from ctypes import wintypes as W
from hdr_integration import menu_actions
from smoke import user
root=pathlib.Path(__file__).resolve().parents[1]
runroot=root/"tests/runs";runroot.mkdir(exist_ok=True)
fixture=runroot/("transitions-"+str(time.time_ns()));fixture.mkdir()
exe=fixture/"AcidWarp2030.exe"
with exe.open("xb") as out:out.write((root/"AcidWarp2030.exe").read_bytes())
ini=exe.with_suffix(".ini")
original=(root/"AcidWarp2030.ini").read_bytes()
with ini.open("xb") as out:out.write(original)
def run(*args):
    return subprocess.check_output([str(exe),*args],timeout=12).decode().strip()
def value(status,name):
    return re.search(r"(?:^| )"+name+r"=([^ \r\n]+)",status)[1]
def button(dialog,id):
    user.SendMessageW(dialog,0x111,id,0);time.sleep(.15)
def title(hwnd):
    text=c.create_unicode_buffer(600);user.GetWindowTextW(hwnd,text,600);return text.value
def test():
    assert run("--status")=="Stopped","Close existing AcidWarp before test"
    foreground=user.GetForegroundWindow()
    p=subprocess.Popen([str(exe),"--internal-worker","tests","--windowed","--mode","2010s"])
    try:
        time.sleep(1.2)
        w=user.FindWindowW("Claire.AcidWarp2030.View.1","AcidWarp 2030")
        assert w and p.poll() is None
        user.SetForegroundWindow(foreground)
        for attempt in range(4):
            try:ctrl,actions=menu_actions(w);break
            except AssertionError:
                if attempt==3:raise
                time.sleep(.5)
        user.SetForegroundWindow(foreground)
        assert "Previous pattern (Backspace)" in actions and "Time between patterns and fading..." in actions
        def settings(hold="120",fade="0.4",cross="0",save=False):
            user.SendMessageW(ctrl,0x111,actions["Time between patterns and fading..."],0)
            time.sleep(.15)
            d=user.FindWindowW("#32770","AcidWarp2030 - Pattern transition settings");assert d
            user.SetForegroundWindow(foreground)
            for id,text in [(1001,hold),(1002,fade),(1003,cross)]:
                assert user.SendMessageW(user.GetDlgItem(d,id),0xc,0,c.c_wchar_p(text))
            time.sleep(.1)
            assert user.IsWindowEnabled(user.GetDlgItem(d,1))
            if "-" in fade:
                a,b=fade.split("-")
                assert title(user.GetDlgItem(d,1102))==f"Random fade length between {a} and {b} seconds"
            if cross=="0":assert "Disabled (default)" in title(user.GetDlgItem(d,1103))
            button(d,1005 if save else 1)
            assert not user.IsWindow(d)
            user.SetForegroundWindow(foreground)
        settings()
        assert ini.read_bytes()==original,"Apply this run saved defaults"
        s=run("--status")
        for _ in range(50):
            if value(s,"fading")=="0":break
            time.sleep(.1);s=run("--status")
        assert value(s,"fading")=="0"
        print(s,flush=True);first=value(s,"pattern")
        assert value(s,"fade_seconds")=="0.4"
        user.SendMessageW(w,0x100,32,1);time.sleep(.6)
        assert value(run("--status"),"pattern")!=first
        user.SendMessageW(w,0x100,8,1);time.sleep(.6)
        assert value(run("--status"),"pattern")==first
        print("PASS app/tray shared Settings menu, live English descriptions, session-only apply and Backspace",flush=True)
        settings(cross="2")
        user.SendMessageW(w,0x100,32,1);time.sleep(.5)
        s=run("--status")
        assert 0<float(value(s,"crossfade_blend"))<1 and value(s,"fading")=="1",s
        time.sleep(1.8);assert value(run("--status"),"fading")=="0"
        print("PASS live GPU crossfade completes without controller or renderer failure",flush=True)
        if user.GetSystemMetrics(80)>1:
            settings(cross="1")
            run("--mode","2030s");run("--wallpaper");time.sleep(2.5)
            before=run("--status")
            patterns=[value(line,"pattern") for line in before.splitlines()[1:]]
            assert len(patterns)==user.GetSystemMetrics(80)
            run("--next");time.sleep(1.3)
            changed=[value(line,"pattern") for line in run("--status").splitlines()[1:]]
            assert all(a!=b for a,b in zip(patterns,changed))
            user.SendMessageW(ctrl,0x111,actions["Previous pattern (Backspace)"],0);time.sleep(1.3)
            restored=[value(line,"pattern") for line in run("--status").splitlines()[1:]]
            assert restored==patterns
            run("--windowed");time.sleep(.3)
            print("PASS mixed-monitor wallpaper crossfades and independent histories on",len(patterns),"monitors",flush=True)
        settings(fade="0")
        user.SendMessageW(w,0x100,32,1);time.sleep(.1)
        assert value(run("--status"),"fading")=="0"
        user.SendMessageW(ctrl,0x111,actions["Time between patterns and fading..."],0);time.sleep(.1)
        d=user.FindWindowW("#32770","AcidWarp2030 - Pattern transition settings")
        user.SendMessageW(user.GetDlgItem(d,1002),0xc,0,c.c_wchar_p("30-10"));time.sleep(.1)
        assert not user.IsWindowEnabled(user.GetDlgItem(d,1))
        button(d,2)
        settings(fade="10-30",save=True)
        saved=configparser.ConfigParser();saved.read(ini)
        assert saved["Animation"]["FadeSeconds"]=="10-30" and saved["Animation"]["CrossfadeSeconds"]=="0"
        user.SendMessageW(w,0x100,32,1);time.sleep(.1)
        duration=float(value(run("--status"),"transition_length"));assert 10<=duration<=30
        run("--quit");assert p.wait(timeout=8)==0
        p=subprocess.Popen([str(exe),"--internal-worker","tests","--windowed"]);time.sleep(1)
        assert value(run("--status"),"fade_seconds")=="10-30"
        assert (root/"AcidWarp2030.ini").read_bytes()==original
        print("PASS zero fade, invalid range rejection, randomized transition, explicit persistence and restart",flush=True)
    finally:
        if p.poll() is None:run("--quit");p.wait(timeout=10)
if __name__=="__main__":
    report=root/"tests/reports/transitions-1.10.0.txt";n=0
    while report.exists():
        n+=1;report=root/f"tests/reports/transitions-1.10.0 ({n}).txt"
    with report.open("x",encoding="utf-8") as log,contextlib.redirect_stdout(log),contextlib.redirect_stderr(log):
        try:test()
        except Exception:
            import traceback;traceback.print_exc();raise
    print(report.read_text(encoding="utf-8"))
