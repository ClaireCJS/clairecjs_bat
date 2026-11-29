"""Regression test for explicit palette-speed persistence."""
import configparser
import re
import subprocess
import time
from smoke import exe,run,user
from hdr_integration import menu_actions

def stored_speed():
    config=configparser.ConfigParser()
    config.read(exe.with_suffix(".ini"))
    return float(config["Animation"]["PaletteStepMilliseconds"])

def launch():
    process=subprocess.Popen([str(exe),"--internal-worker","tests","--windowed"],stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    time.sleep(1.2)
    assert process.poll() is None
    window=user.FindWindowW("Claire.AcidWarp2030.View.1","AcidWarp 2030")
    controller,actions=menu_actions(window)
    return process,window,controller,actions

if __name__=="__main__":
    assert run("--status")=="Stopped"
    baseline=stored_speed()
    assert abs(baseline-54.925493)<.000001,"Test expects the original saved rate"
    process=None
    try:
        process,w,ctrl,actions=launch()
        user.SendMessageW(w,0x100,0x27,1)
        assert "palette_step_ms=50" in run("--status")
        assert stored_speed()==baseline
        # Saving another setting must not also save the temporary speed.
        user.SendMessageW(w,0x100,0x26,1)
        assert stored_speed()==baseline
        user.SendMessageW(w,0x100,0x28,1)
        user.SendMessageW(ctrl,0x111,actions["Save current palette speed as default"],0)
        assert stored_speed()==50
        run("--quit");assert process.wait(timeout=10)==0
        process,w,ctrl,actions=launch()
        assert "palette_step_ms=50" in run("--status")
        user.SendMessageW(w,0x100,0xbb,1)
        assert stored_speed()==50
        user.SendMessageW(ctrl,0x111,actions["Save current palette speed as default"],0)
        assert stored_speed()==baseline
        print("PASS: arrows and resets are temporary; explicit menu save persists across restart; duration does not save speed")
    finally:
        if process and process.poll() is None:
            user.SendMessageW(w,0x100,0xbb,1)
            user.SendMessageW(ctrl,0x111,actions["Save current palette speed as default"],0)
            run("--quit");process.wait(timeout=10)
