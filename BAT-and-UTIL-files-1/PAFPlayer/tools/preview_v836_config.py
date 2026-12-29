"""Isolated UI preview: all writes stay in memory; the playing player is read-only."""
from pathlib import Path
import sys,json,urllib.request,urllib.error
from http.server import BaseHTTPRequestHandler,ThreadingHTTPServer
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(ROOT/'src'))
from PAFPlayer_title_throb import settings_from_persisted
from PAFPlayer_waveshare_timing import load_last_test
state={**settings_from_persisted({}),'waveshare_lyric_advance_ms':0}
class Handler(BaseHTTPRequestHandler):
 def log_message(self,*args):pass
 def send(self,data,kind='application/json',code=200):
  if not isinstance(data,bytes):data=json.dumps(data).encode()
  self.send_response(code);self.send_header('Content-Type',kind);self.send_header('Content-Length',str(len(data)));self.end_headers();self.wfile.write(data)
 def do_GET(self):
  if self.path=='/':return self.send((ROOT/'tests/reports/v836-full-config-preview.html').read_bytes(),'text/html; charset=utf-8')
  if self.path.startswith('/screens'):
   self.send_response(302);self.send_header('Location','http://127.0.0.1:36663/screens'+('?embedded=1' if '?' in self.path else ''));self.end_headers();return
  if self.path=='/api/control-schema':return self.send((ROOT/'tests/reports/v836-control-schema.json').read_bytes())
  if self.path=='/api/waveshare-timing':return self.send({'last_test':load_last_test(ROOT)})
  try:
   with urllib.request.urlopen('http://127.0.0.1:666'+self.path,timeout=10) as response:data=response.read();kind=response.headers.get('Content-Type','application/json')
   if self.path=='/api/status':data=json.dumps({**json.loads(data),**state,'version':'V836 PREVIEW'}).encode()
   self.send(data,kind)
  except (OSError,ValueError) as exc:self.send({'error':str(exc)},code=503)
 def do_POST(self):
  data=json.loads(self.rfile.read(int(self.headers.get('Content-Length','0'))))
  action=data.get('action','')
  if action.startswith('web-set:'):
   _,key,value=action.split(':',2)
   if key in state:state[key]=int(value)
  self.send({'accepted':True,'preview_only':True})
print('Read-only config preview http://127.0.0.1:36664',flush=True)
ThreadingHTTPServer(('127.0.0.1',36664),Handler).serve_forever()
