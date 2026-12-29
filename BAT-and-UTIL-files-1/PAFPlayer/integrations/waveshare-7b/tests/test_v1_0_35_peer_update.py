import hashlib
import http.server
import json
from pathlib import Path
import socket
import struct
import threading
import time
import urllib.error
import urllib.request
import sys
sys.path.append(str(Path("build-tools/venv310/Lib/site-packages").resolve()))
import serial

board="192.168.87.100"
pc="192.168.87.72"
local_player="http://127.0.0.1:666"
peer_url=f"http://{board}:36661"
image=Path("releases/PAFPlayer_Waveshare_7B_v1.0.35_app.bin").read_bytes()
expected=hashlib.sha256(image).hexdigest()
def fetch(url, seconds=3):
    with urllib.request.urlopen(url, timeout=seconds) as response:
        return response.read(), response.headers
def wait_for(path, predicate, seconds):
    deadline=time.monotonic()+seconds
    while time.monotonic()<deadline:
        try:
            data,_=fetch(peer_url+path)
            if predicate(data):return data
        except OSError:
            pass
        time.sleep(.5)
    raise RuntimeError(f"Timed out checking {path}")

counts={}
class Proxy(http.server.BaseHTTPRequestHandler):
    def log_message(self,*args):pass
    def do_GET(self):
        route=self.path.partition("?")[0]
        counts[route]=counts.get(route,0)+1
        try:
            if route=="/firmware":
                data=image
                headers={}
            else:
                data,headers=fetch(local_player+self.path)
        except OSError:
            self.send_error(404)
            return
        self.send_response(200)
        self.send_header("Content-Length",str(len(data)))
        for name in ("X-PAF-Server-Time","X-PAF-Local-Seconds"):
            if name in headers:self.send_header(name,headers[name])
        self.end_headers()
        self.wfile.write(data)
server=http.server.ThreadingHTTPServer((pc,36661),Proxy)
threading.Thread(target=server.serve_forever,daemon=True).start()
done=threading.Event()
def announce():
    with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
        sock.bind((pc,0))
        data=struct.pack("<I4sQQ",0x31574150,socket.inet_aton(pc),0x123456789ac8,26000)
        while not done.is_set():
            sock.sendto(data,(board,36660))
            done.wait(.25)
threading.Thread(target=announce,daemon=True).start()
try:
    end=time.monotonic()+18
    while time.monotonic()<end and counts.get("/api/status",0)<3:time.sleep(.25)
    assert counts.get("/api/status",0)>=3, f"No follower status requests: {counts}"
    print("The board followed the emulated newer touch and fetched live status from it",flush=True)
    port=serial.Serial(port=None,baudrate=115200,timeout=.25)
    port.port="COM5"
    port.dtr=port.rts=False
    with port:
        port.write(f"PAF_UPDATE {expected}\n".encode("ascii"))
        pending=set(["Verified peer firmware","App version:      1.0.35"])
        end=time.monotonic()+38
        while pending and time.monotonic()<end:
            line=port.readline().decode("utf-8","replace").strip()
            for marker in set(pending):
                if marker in line:
                    print(line,flush=True)
                    pending.remove(marker)
            if "Peer update queued" in line or "LoadProhibited" in line:print(line,flush=True)
            if "Peer update failed" in line:raise RuntimeError(line)
        assert not pending, f"Missing OTA confirmation: {pending}; relay requests: {counts}"
        end=time.monotonic()+15
        while time.monotonic()<end:
            line=port.readline().decode("utf-8","replace").strip()
            if any(t in line for t in ("paf_", "Cached", "App version", "assert", "E (","Backtrace","panic","sta ip")):print(line,flush=True)
finally:
    done.set()
    server.shutdown()
wait_for("/api/status",lambda data: bool(json.loads(data).get("version")),16)
assert wait_for("/firmware",lambda data: hashlib.sha256(data).hexdigest()==expected,10)==image
print("The board is running and serving the exact v1.0.35 image",flush=True)

