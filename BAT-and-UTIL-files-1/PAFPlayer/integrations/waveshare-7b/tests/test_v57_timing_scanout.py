"""Install v58 and stress cached cues without changing PAFPlayer playback."""
import argparse
import hashlib
import http.server
import json
from pathlib import Path
import re
import socket
import struct
import sys
import threading
import time
import urllib.request
sys.path.append(str(Path('build-tools/venv310/Lib/site-packages').resolve()))
import serial

parser = argparse.ArgumentParser()
parser.add_argument('--duration', type=float, default=180)
parser.add_argument('--install', action='store_true')
parser.add_argument('--advance-ms',type=float,default=45)
parser.add_argument('--report', type=Path, required=True)
args = parser.parse_args()
pc, board = '192.168.87.72', '192.168.87.100'
image = Path('build-tools/release-build-1.0.30-release/pafplayer_waveshare_7b.bin').read_bytes()
digest = hashlib.sha256(image).hexdigest()

def get(url, timeout=6):
    with urllib.request.urlopen(url, timeout=timeout) as response:
        return response.read()

def device():
    return json.loads(get('http://'+board+':36661/device'))

original = json.loads(get('http://127.0.0.1:666/api/status'))
try:
    art = get('http://127.0.0.1:666/api/art?display=waveshare7b-canvas&index=0', 15)
except urllib.error.HTTPError as exc:
    if exc.code != 404: raise
    import io
    from PIL import Image,ImageDraw
    canvas=Image.new('RGB',(1024,600),'#f3dfb8');draw=ImageDraw.Draw(canvas)
    for x in range(0,1024,64):draw.rectangle((x,0,x+31,599),fill=(240,210,x//4))
    stream=io.BytesIO();canvas.save(stream,format='JPEG',quality=88);art=stream.getvalue()

lines = [
    'A bright cue arrives on time.',
    'Preparing this longer upcoming line before it appears avoids layout work at the boundary.',
    'Short line.',
    'One row now\nand another row below.',
    'Caf\u00e9 lights and ordinary letters stay in place.',
    'The next sentence has a different length and a different wrap.',
    'Counting frames while the picture changes.',
    '',
]
timeline = []
t = 0.0
for i in range(200):
    timeline.append([round(t, 3), lines[i % len(lines)]])
    t += 16 if i % 32 == 31 else 1.3
started = time.monotonic()
visit = 58000
counts = {}
installed = not args.install

class Proxy(http.server.BaseHTTPRequestHandler):
    def log_message(self, *args): pass
    def do_GET(self):
        route = self.path.partition('?')[0]
        counts[route] = counts.get(route, 0) + 1
        epoch = time.time()
        position = time.monotonic() - started
        if route == '/api/status':
            data = json.dumps(dict(program='PAFPlayer test', version='V834', playing=installed,
                paused=not installed, speed=1, waveshare_lyric_advance_ms=args.advance_ms, position_seconds=position, lyric_position_seconds=position,
                lyric_clock_epoch=epoch, track_visit=visit, duration_seconds=t,
                metadata={'Artist':'PAFPlayer timing test','Song':'Prepared cue boundaries',
                          'Album':'Scanout stress test','Year':'2026'},
                track={'path':'test://waveshare-cue-probe'}, lyric_timeline=timeline if installed else [],
                art_count=1 if installed else 0, art_generation=100 + int(position/20))).encode()
        elif route == '/firmware': data = image
        elif route == '/api/art': data = art
        else:
            self.send_error(404); return
        self.send_response(200)
        self.send_header('Content-Length', str(len(data)))
        self.send_header('X-PAF-Server-Time', str(epoch))
        local = time.localtime(epoch)
        self.send_header('X-PAF-Local-Seconds', str(local.tm_hour*3600+local.tm_min*60+local.tm_sec))
        self.end_headers()
        try: self.wfile.write(data)
        except (ConnectionError, OSError): pass

server = http.server.ThreadingHTTPServer((pc,36661), Proxy)
threading.Thread(target=server.serve_forever, daemon=True).start()
done = threading.Event()

def announce():
    with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
        sock.bind((pc,0))
        packet = struct.pack('<I4sQQ',0x31574150,socket.inet_aton(pc),0x123456789ad7,int(time.time()*1000))
        while not done.is_set():
            sock.sendto(packet,(board,36660)); done.wait(.25)

threading.Thread(target=announce, daemon=True).start()
port = serial.Serial(port=None, baudrate=115200, timeout=.2)
port.port = 'COM5'; port.dtr = port.rts = False
metrics, samples, presented = [], [], []
args.report.parent.mkdir(parents=True, exist_ok=True)
log_path = args.report.with_suffix('.serial.txt')
if args.report.exists() or log_path.exists(): raise FileExistsError(args.report)
log = log_path.open('x', encoding='utf-8')

receive_pending = bytearray()
def read_line():
    receive_pending.extend(port.readline())
    if not receive_pending.endswith(b'\n'): return ''
    line = receive_pending.decode('utf-8','replace').strip()
    receive_pending.clear()
    if line:
        log.write(line+'\n'); log.flush()
        if any(s in line for s in ('Lyric preparation', 'Cached song', 'Verified peer', 'App version', 'PAFSTATS')):
            print(line, flush=True)
    if any(s in line for s in ('Guru Meditation','Backtrace:','Peer update failed')):
        raise RuntimeError(line)
    return line

try:
    with port:
        if args.install:
            port.rts = True; time.sleep(.1); port.rts = False
        until = time.monotonic()+45
        while not counts.get('/api/status') and time.monotonic()<until:
            read_line()
        assert counts.get('/api/status'), 'Device did not follow test leader'
        if args.install:
            port.write(('PAF_UPDATE '+digest+'\n').encode())
            pending = {'Verified peer firmware','App version:      1.0.58'}
            until = time.monotonic()+120
            while pending and time.monotonic()<until:
                line = read_line()
                pending = {marker for marker in pending if marker not in line}
            assert not pending, ('Update did not finish',pending)
            installed = True
        until = time.monotonic()+30
        while time.monotonic()<until:
            try:
                if device().get('version') == '1.0.58': break
            except OSError: pass
            read_line()
        else: raise RuntimeError('v58 did not reconnect')
        until = time.monotonic()+60
        while 'Cold-cache startup complete; scanout 30 MHz' not in log_path.read_text(encoding='utf-8').split('App version:      1.0.58')[-1]:
            if time.monotonic() >= until: raise RuntimeError('Cold startup did not reach normal scanout')
            read_line()
        port.write(b'PAF_LAYOUT_TEST\n')
        until = time.monotonic()+20
        while time.monotonic()<until:
            validation = read_line()
            if validation.startswith('PAFLAYOUT'):
                assert validation == 'PAFLAYOUT mismatches=0', validation
                print(validation, flush=True)
                break
        else: raise RuntimeError('Layout reference comparison did not finish')
        started = time.monotonic(); visit = 58001
        next_sample = started+12
        end = started+args.duration
        pending_metric = None
        while time.monotonic()<end:
            line = read_line()
            age = time.monotonic()-started
            if age >= 12:
                display_match = re.search(r'Lyric refresh-complete cue=([\d.]+) raw_delta_ms=(-?[\d.]+) advance_ms=([\d.]+) intrinsic_ms=(-?[\d.]+) render_ms=([\d.]+)',line)
                if display_match:
                    presented.append(dict(zip(('cue','raw_delta_ms','advance_ms','intrinsic_ms','render_ms'),map(float,display_match.groups()))))
                match = re.search(r'Lyric visit=58001 cue=([\d.]+)s.*delta_ms=(-?\d+)',line)
                if match:
                    pending_metric = {'cue':float(match[1]),'delay_ms':int(match[2])}
                    metrics.append(pending_metric)
                match = re.search(r'Lyric preparation ([\d.]+) ms, cached=(\d) prelayout=(\d)',line)
                if match and pending_metric is not None:
                    pending_metric.update(preparation_ms=float(match[1]), glyphs_ready=int(match[2]), prelayout=int(match[3]))
                    pending_metric = None
            if time.monotonic() >= next_sample:
                state = device(); state['test_seconds']=round(age,3); samples.append(state)
                print('RGB sample:', json.dumps(state), flush=True)
                next_sample = time.monotonic()+15
        port.write(b'PAF_STATS\n')
        until = time.monotonic()+1
        while time.monotonic()<until:
            line = read_line()
            match = re.search(r'Lyric preparation ([\d.]+) ms, cached=(\d) prelayout=(\d)',line)
            if match and pending_metric is not None:
                pending_metric.update(preparation_ms=float(match[1]), glyphs_ready=int(match[2]), prelayout=int(match[3]))
                pending_metric = None
finally:
    done.set(); server.shutdown(); server.server_close(); log.close()

# Restore the real player's payload automatically after the test peer expires.
until = time.monotonic()+35
while time.monotonic()<until:
    try:
        state = device()
        if state.get('leader') and state.get('version')=='1.0.58': break
    except OSError: pass
    time.sleep(.5)
else: raise RuntimeError('Device did not return to real PAFPlayer')
after = json.loads(get('http://127.0.0.1:666/api/status'))
art_renders = log_path.read_text(encoding='utf-8').split('App version:      1.0.58')[-1].count('Displaying cover')
report = dict(presented=presented, advance_ms=args.advance_ms, art_renders=art_renders, version='1.0.58', app_sha256=digest, requests=counts, cues=metrics,
    scanout=samples, restored=state, player_before={k:original.get(k) for k in ('version','playing','paused')},
    player_after={k:after.get(k) for k in ('version','playing','paused')})
args.report.write_text(json.dumps(report,indent=2), encoding='utf-8')
assert 'Cold-cache startup complete; scanout 30 MHz' in log_path.read_text(encoding='utf-8'), 'Display never reached normal scanout speed'
assert samples[0]['rgb_underruns'] == 0, 'Cold startup underrun'
assert art_renders >= 3, 'Artwork was not successfully displayed and changed during stress'
assert len(metrics)>=20, ('Too few measured cue transitions',len(metrics))
assert len(samples)>=2 and samples[0]['rgb_frames']>0, 'RGB telemetry is not active'
assert samples[-1]['rgb_underruns']==samples[0]['rgb_underruns'], 'RGB DMA underruns during stress'
assert max(m['delay_ms'] for m in metrics)<46, 'Cue delay still reaches 46 ms'
assert max(m.get('preparation_ms',0) for m in metrics)<5, 'Prepared cue application exceeded 5 ms'
assert all(m.get('glyphs_ready')==1 for m in metrics), 'A cue still used runtime-scaled glyphs'
assert all(m.get('prelayout')==1 for m in metrics), 'Upcoming layout was not prepared'
print('PASS:', len(metrics), 'cues; max delay', max(m['delay_ms'] for m in metrics),
      'ms; max preparation',max(m.get('preparation_ms',0) for m in metrics),'ms; no new DMA underruns',flush=True)

assert len(presented)>=20,'Missing refresh-completion samples'
assert all(abs(m['intrinsic_ms']-(m['raw_delta_ms']+m['advance_ms']))<.21 for m in presented),'Advance hid measured latency'
print('Refresh completion: raw range',min(m['raw_delta_ms'] for m in presented),max(m['raw_delta_ms'] for m in presented),'intrinsic max',max(m['intrinsic_ms'] for m in presented),flush=True)
