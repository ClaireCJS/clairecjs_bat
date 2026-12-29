"""Observe complete boot/refill counters over repeated hardware resets."""
import argparse,json,sys,time,urllib.request
from pathlib import Path
sys.path.append(str(Path('build-tools/venv310/Lib/site-packages').resolve()))
import serial
p=argparse.ArgumentParser();p.add_argument('--version',required=True);p.add_argument('--rounds',type=int,default=3);p.add_argument('--seconds',type=float,default=30);p.add_argument('--report',type=Path,required=True);a=p.parse_args()
logpath=a.report.with_suffix('.serial.txt')
if a.report.exists() or logpath.exists():raise FileExistsError(a.report)
def get(url):
 with urllib.request.urlopen(url,timeout=2) as r:return json.load(r)
before=get('http://127.0.0.1:666/api/status')
port=serial.Serial(port=None,baudrate=115200,timeout=.05);port.port='COM5';port.dtr=port.rts=False
rounds=[];stages=[]
with port,logpath.open('x',encoding='utf-8') as log:
 for index in range(a.rounds):
  port.rts=True;time.sleep(.15);port.rts=False
  start=time.monotonic();next_poll=start+5;samples=[];stage={"normal_scanout":False,"recovery_running":False,"artwork_seen":False}
  log.write('RESET '+str(index+1)+'\n');log.flush()
  while time.monotonic()-start<a.seconds:
   line=port.readline().decode('utf-8','replace').strip()
   if line:
    log.write(line+'\n');log.flush()
    if 'Cold-cache startup complete; scanout 30 MHz' in line:stage['normal_scanout']=True
    if 'Backlight registers verified' in line:stage['recovery_running']=True
    if 'Displaying cover' in line:stage['artwork_seen']=True
    if any(x in line for x in ('RGB refill','App version','Cached song','Displaying cover')):print(line,flush=True)
   if time.monotonic()>=next_poll:
    try:
     state=get('http://192.168.87.100:36661/device')
     if state.get('version')==a.version and state.get('uptime_ms',999999)<a.seconds*1000:samples.append(state)
    except OSError:pass
    next_poll=time.monotonic()+2
  assert samples,'No startup telemetry'
  rounds.append(samples);stages.append(stage)
  print('BOOT',index+1,json.dumps(samples[-1]),flush=True)
after=get('http://127.0.0.1:666/api/status')
result=dict(version=a.version,boots=rounds,stages=stages,player_before={k:before.get(k) for k in ('version','playing','paused')},player_after={k:after.get(k) for k in ('version','playing','paused')})
with a.report.open('x',encoding='utf-8') as f:json.dump(result,f,indent=2)
assert all(s['normal_scanout'] and s['recovery_running'] for s in stages),'Startup did not reach normal speed with recovery running'
assert all(s[-1]['rgb_underruns']==0 for s in rounds),'Startup underrun detected; diagnostics saved'
print('PASS: zero startup underruns across',len(rounds),'boots',flush=True)
