"""Verify Alt+N against the live command interface without changing defaults."""
import ctypes as c
import pathlib,subprocess,time
root=pathlib.Path(__file__).resolve().parents[1]
exe=str(root/"AcidWarp2030.exe")
def run(*args):
    return subprocess.check_output([exe,*args],timeout=10).decode()
assert "Stopped" in run("--status"),"Close existing visualizer before test"
before=(root/"AcidWarp2030.ini").read_bytes()
p=subprocess.Popen([exe,"--internal-worker","tests","--windowed","--nits","1500"])
try:
    for _ in range(100):
        w=c.windll.user32.FindWindowW("Claire.AcidWarp2030.View.1","AcidWarp 2030")
        if w:break
        time.sleep(.1)
    assert w
    for expected in (3000,1500,3000,1500):
        c.windll.user32.PostMessageW(w,0x104,ord("N"),1|(1<<29))
        time.sleep(.2)
        assert "nits="+str(expected)+" " in run("--status")
    assert before==(root/"AcidWarp2030.ini").read_bytes()
    print("PASS Alt+N cycles 3000/1500 repeatedly; INI unchanged. Ctrl+Alt+N sequence verified by source review.")
finally:
    run("--quit");p.wait(timeout=10)
