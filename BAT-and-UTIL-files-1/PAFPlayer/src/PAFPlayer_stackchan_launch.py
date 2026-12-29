"""Launch the existing PC StackChan face; never start its physical-robot mode."""
from pathlib import Path
import os
import re
import subprocess
import threading

ALIASES=frozenset(('robot','stackchan','chan','sc'))
_lock=threading.Lock()
_process=None


def is_stackchan_command(value):
    return str(value).strip().lstrip('#').casefold() in ALIASES


def installation(roots=None):
    roots=roots or (Path(r'C:\util2\stackchan\Hermes'),Path(r'C:\Git\AI_StackChan_Ex\stackchan-preview'))
    explicit=os.environ.get('PAFPLAYER_STACKCHAN_APP')
    for root in roots:
        root=Path(root)
        candidates=[Path(explicit)] if explicit else list(root.glob('StackChan-Lyrics-v*.pyw'))
        candidates=[p for p in candidates if p.is_file()]
        def version(path):
            m=re.search(r'-v(\d+)\.(\d+)\.(\d+)\.pyw$',path.name)
            return tuple(map(int,m.groups())) if m else (0,0,0)
        interpreter=Path(os.environ['PAFPLAYER_STACKCHAN_PYTHON']) if os.environ.get('PAFPLAYER_STACKCHAN_PYTHON') else root/'overlay-env-1.1.0/Scripts/pythonw.exe'
        if not interpreter.is_file():interpreter=root/'overlay-env-1.1.0/Scripts/python.exe'
        if candidates and interpreter.is_file():return interpreter,max(candidates,key=version)
    raise ValueError('The installed StackChan PC face or its Python environment was not found')


def existing_face():
    if os.name!='nt':return None
    import ctypes
    from ctypes import wintypes
    user=ctypes.WinDLL('user32',use_last_error=True)
    callback_type=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
    user.GetWindowTextW.argtypes=[wintypes.HWND,wintypes.LPWSTR,ctypes.c_int]
    user.IsWindowVisible.argtypes=[wintypes.HWND]
    windows=[]
    @callback_type
    def visit(hwnd,unused):
        title=ctypes.create_unicode_buffer(512)
        if user.IsWindowVisible(hwnd) and user.GetWindowTextW(hwnd,title,len(title)) and title.value.startswith('StackChan Lyrics'):
            windows.append(hwnd)
        return True
    user.EnumWindows(visit,0)
    return windows[0] if windows else None


def launch_face(server='127.0.0.1:666',*,roots=None,process_factory=None,window_finder=None):
    global _process
    with _lock:
        if _process is not None and _process.poll() is None:return {'launched':False,'pid':_process.pid,'message':'StackChan PC face is already open'}
        window=(window_finder or existing_face)()
        if window:return {'launched':False,'message':'StackChan PC face is already open'}
        interpreter,script=installation(roots)
        flags=getattr(subprocess,'CREATE_NO_WINDOW',0)|getattr(subprocess,'CREATE_NEW_PROCESS_GROUP',0)
        _process=(process_factory or subprocess.Popen)([str(interpreter),str(script),server],cwd=str(script.parent),creationflags=flags)
        return {'launched':True,'pid':_process.pid,'message':'Opened the StackChan PC face'}
