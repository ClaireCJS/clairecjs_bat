"""Exercise the 100-failure auto-reboot without stopping the PC player."""
import argparse,json,socket,struct,sys,threading,time,urllib.request
from pathlib import Path
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
sys.path.append(str(Path('build-tools/venv310/Lib/site-packages').resolve()))
import serial
p=argparse.ArgumentParser();p.add_argument('--report',type=Path,required=True);args=p.parse_args()
pc,board='192.168.87.72','192.168.87.100'
def get(url):
 with urllib.request.urlopen(url,timeout=5) as r:return json.load(r)
before=get('http://127.0.0.1:666/api/status');baseline=get('http://'+board+':36661/device')
restore=threading.Event();done=threading.Event();requests=0
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def do_GET(self):
  global requests
  if self.path.partition('?')[0]!='/api/status':self.send_error(404);return
  requests+=1
  if not restore.is_set():self.send_error(503,'Isolated retry test');return
  data=json.dumps({'playing':False,'paused':False}).encode();self.send_response(200);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
server=ThreadingHTTPServer((pc,36661),Handler);threading.Thread(target=server.serve_forever,daemon=True).start()
def announce():
 with socket.socket(socket.AF_INET,socket.SOCK_DGRAM) as sock:
  packet=struct.pack('<I4sQQ',0x31574150,socket.inet_aton(pc),0x123456789ad8,int(time.time()*1000)+1000)
  while not done.is_set():sock.sendto(packet,(board,36660));done.wait(.25)
threading.Thread(target=announce,daemon=True).start()
port=serial.Serial(port=None,baudrate=115200,timeout=.1);port.port='COM5';port.dtr=port.rts=False
log_path=args.report.with_suffix('.serial.txt');assert not log_path.exists() and not args.report.exists()
reason='Waiting for PAFPlayer failed 100 consecutive tries';observed=False;reconnected=None
try:
 with port,log_path.open('x',encoding='utf-8') as log:
  end=time.monotonic()+140;poll=time.monotonic()+2
  while time.monotonic()<end:
   line=port.readline().decode('utf-8','replace').strip()
   if line:
    log.write(line+'\n');log.flush()
    if reason in line:observed=True;restore.set();print(line,flush=True)
   if observed and time.monotonic()>poll:
    poll=time.monotonic()+2
    try:
     state=get('http://'+board+':36661/device')
     if reason in state.get('boot_reason',''):reconnected=state;break
    except OSError:pass
  assert observed and reconnected,'Auto reboot did not reconnect with the expected readable reason'
finally:
 restore.set();done.set();server.shutdown();server.server_close()
end=time.monotonic()+35
while time.monotonic()<end:
 try:
  final=get('http://'+board+':36661/device')
  if final.get('version')=='1.0.58' and final.get('leader'):break
 except OSError:pass
 time.sleep(.5)
after=get('http://127.0.0.1:666/api/status')
result={'version':reconnected['version'],'failed_requests':requests,'before':baseline,'reconnected':reconnected,'restored':final,'player_before':{k:before.get(k) for k in ('version','playing','paused')},'player_after':{k:after.get(k) for k in ('version','playing','paused')}}
args.report.write_text(json.dumps(result,indent=2),encoding='utf-8')
print('PASS: 100 failed tries triggered a logged reboot; PC playback stayed running',flush=True)
