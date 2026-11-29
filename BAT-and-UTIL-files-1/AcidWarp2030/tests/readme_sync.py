"""Verify startup-only README synchronization using isolated runnable copies."""
from pathlib import Path
import concurrent.futures,contextlib,ctypes,datetime,os,subprocess,time
root=Path(__file__).resolve().parents[1]
runs=root/"tests/runs";runs.mkdir(exist_ok=True)
suite=runs/("readme-sync-"+str(time.time_ns()));suite.mkdir()
binary=(root/"AcidWarp2030.exe").read_bytes()
stamp=time.time_ns()-10_000_000_000
def fresh(name,a=None,b=None,ta=stamp,tb=stamp+1_000_000_000):
    home=suite/name;home.mkdir()
    with (home/"AcidWarp2030.exe").open("xb") as stream:stream.write(binary)
    for relative,text,when in [("README.md",a,ta),("docs/README.md",b,tb)]:
        if text is None:continue
        path=home/relative;path.parent.mkdir(exist_ok=True)
        with path.open("xb") as stream:stream.write(text)
        os.utime(path,ns=(when,when))
    return home
def run(home,*args):
    result=subprocess.run([str(home/"AcidWarp2030.exe"),*(args or ("--status",))],capture_output=True,timeout=8)
    assert result.returncode==0,result.stderr
    return result
def backups(home):return list((home/"backups").glob("*.bak"))
def expect(home,text,old=None):
    assert (home/"README.md").read_bytes()==text
    assert (home/"docs/README.md").read_bytes()==text
    if old is not None:assert any(p.read_bytes()==old for p in backups(home))
def test():
    home=fresh("docs-newer",b"root old",b"docs new");run(home);expect(home,b"docs new",b"root old")
    assert (home/"README.md").stat().st_mtime_ns==(home/"docs/README.md").stat().st_mtime_ns
    home=fresh("root-newer",b"root new",b"docs old",stamp+2_000_000_000,stamp);run(home);expect(home,b"root new",b"docs old")
    home=fresh("tie",b"root wins",b"docs preserved",stamp,stamp);run(home);expect(home,b"root wins",b"docs preserved")
    for name,a,b in [("missing-root",None,b"docs"),("missing-docs",b"root",None)]:
        home=fresh(name,a,b);run(home);expect(home,a if a is not None else b);assert not backups(home)
    home=fresh("both-missing");run(home);assert not (home/"README.md").exists() and not (home/"docs").exists()
    home=fresh("equal",b"same",b"same");before=(home/"README.md").stat().st_mtime_ns
    run(home);assert (home/"README.md").stat().st_mtime_ns==before and not backups(home)
    print("PASS newer in either direction, tie rule, missing copies, timestamp preservation and identical no-op",flush=True)
    home=fresh("collision",b"old",b"new")
    archive=home/"backups";archive.mkdir()
    name="README.md.bak."+datetime.datetime.now().strftime("%Y%m%d%H%M")+".replaced-by-chatgpt.bak"
    occupied=archive/name
    with occupied.open("xb") as stream:stream.write(b"existing backup")
    run(home);expect(home,b"new",b"old");assert occupied.read_bytes()==b"existing backup"
    home=fresh("backup-failure",b"old stays",b"new stays")
    with (home/"backups").open("xb") as stream:stream.write(b"occupied path")
    result=run(home)
    assert b"README synchronization:" in result.stderr
    assert (home/"README.md").read_bytes()==b"old stays" and (home/"docs/README.md").read_bytes()==b"new stays"
    home=fresh("concurrent",b"old",b"new")
    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as pool:list(pool.map(lambda _:run(home),range(8)))
    expect(home,b"new",b"old");assert len(backups(home))==1
    print("PASS collision preservation, refusing replacement without backup, and simultaneous CLI startups",flush=True)
    # A real visualizer must not synchronize edits made after its startup.
    home=fresh("startup-only",b"old",b"initial")
    user=ctypes.windll.user32;foreground=user.GetForegroundWindow()
    process=subprocess.Popen([str(home/"AcidWarp2030.exe"),"--internal-worker","tests","--mode","1990s","--windowed"])
    try:
        for _ in range(100):
            if (home/"README.md").read_bytes()==b"initial":break
            time.sleep(.05)
        expect(home,b"initial",b"old");time.sleep(.4);user.SetForegroundWindow(foreground)
        path=home/"docs/README.md"
        backup=path.with_name(path.name+".bak."+datetime.datetime.now().strftime("%Y%m%d%H%M")+".replaced-by-chatgpt.bak")
        index=0
        while backup.exists():
            index+=1;backup=path.with_name(path.name+f".bak.{datetime.datetime.now():%Y%m%d%H%M}.replaced-by-chatgpt ({index}).bak")
        with backup.open("xb") as stream:stream.write(path.read_bytes())
        assert backup.read_bytes()==path.read_bytes()
        path.write_bytes(b"edited while running")
        time.sleep(5.5)
        assert process.poll() is None
        assert (home/"README.md").read_bytes()==b"initial","README sync ran after startup"
        assert path.read_bytes()==b"edited while running"
        run(home,"--quit");assert process.wait(timeout=8)==0
        expect(home,b"edited while running")
        print("PASS live edits remain untouched during the session; next command startup synchronizes them",flush=True)
    finally:
        if process.poll() is None:run(home,"--quit");process.wait(timeout=8)
        user.SetForegroundWindow(foreground)
if __name__=="__main__":
    report=root/"tests/reports/readme-sync-1.10.1.txt";n=0
    while report.exists():
        n+=1;report=root/f"tests/reports/readme-sync-1.10.1 ({n}).txt"
    with report.open("x",encoding="utf-8") as stream,contextlib.redirect_stdout(stream),contextlib.redirect_stderr(stream):
        try:test()
        except Exception:
            import traceback;traceback.print_exc();raise
    print(report.read_text(encoding="utf-8"))
