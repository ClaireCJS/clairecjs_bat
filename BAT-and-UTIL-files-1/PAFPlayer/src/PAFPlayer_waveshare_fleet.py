"""LAN fleet controls; runnable alongside an already-running PAFPlayer."""
from __future__ import annotations

import argparse
import hashlib
import ipaddress
import json
from pathlib import Path
import secrets
import socket
import struct
import threading
import time
import urllib.request
from urllib.parse import urlsplit
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

PAGE = '''<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>PAFPlayer · Screens</title><style>
body{background:#17131c;color:#f5edf8;font:18px system-ui;max-width:960px;margin:3em auto;padding:1em}
button,input{font:inherit;padding:.5em;margin:.3em;border-radius:.4em}button{background:#d761cf;border:0}
article{padding:1em;border-bottom:1px solid #65506d}small{color:#c9adcf}#message{white-space:pre-wrap}
</style><h1>Waveshare screens</h1><p>The most recently touched screen leads the swarm.</p>
<p><input id="address" placeholder="Screen IP address" aria-label="Screen IP address"><button id="add">Find screen</button></p>
<p id="release"></p><div id="screens"></div><p id="message" role="status"></p>
<script>
let token='';const message=document.querySelector('#message');
async function request(path,body){const r=await fetch(path,{method:body?'POST':'GET',headers:{'Content-Type':'application/json','X-PAF-Fleet-Token':token},body:body?JSON.stringify(body):undefined});const v=await r.json();if(!r.ok)throw Error(v.error||r.status);return v;}
async function action(ip,operation){try{if(!confirm((operation==='reboot'?'Reboot':'Force firmware update on')+' '+ip+'? Saved settings will be preserved.'))return;const v=await request('/api/fleet/action',{ip,operation});message.textContent=v.accepted?'Command accepted. The screen will reconnect after restarting.':'Command was not accepted.';setTimeout(refresh,5000);}catch(e){message.textContent=e.message;}}
async function refresh(){try{const v=await request('/api/fleet');token=v.token||token;document.querySelector('#release').textContent='Available firmware: '+v.release;const list=document.querySelector('#screens');list.replaceChildren();for(const s of v.screens){const row=document.createElement('article'),name=document.createElement('strong'),details=document.createElement('p');name.textContent=s.ip+' · '+(s.leader?'Leader':'Follower');details.textContent=(s.version||'Unavailable')+' · '+(s.id||'')+(s.error?' · '+s.error:'');row.append(name,details);for(const op of ['reboot','update']){const b=document.createElement('button');b.textContent=op==='reboot'?'Reboot':'Force code update';b.disabled=!!s.error;b.onclick=()=>action(s.ip,op);row.append(b);}list.append(row);}}catch(e){message.textContent=e.message;}}
document.querySelector('#add').onclick=async()=>{try{await request('/api/fleet/add',{ip:document.querySelector('#address').value});await refresh();}catch(e){message.textContent=e.message;}};
refresh();setInterval(refresh,5000);
</script>'''


class Fleet:
    def __init__(self, image, version, group, seeds=()):
        self.image = Path(image).read_bytes()
        if not self.image or self.image[0] != 0xE9:
            raise ValueError('Expected an ESP32 app-only image')
        self.digest = hashlib.sha256(self.image).hexdigest()
        self.version = version
        self.groups = {socket.inet_aton(str(ipaddress.IPv4Address(group)))} if group else {
            socket.inet_aton(row[4][0]) for row in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
        }
        self.token = secrets.token_urlsafe(32)
        self.lock = threading.Lock()
        self.screens = {}
        self.stop = threading.Event()
        for seed in seeds:
            self.add(seed)

    def add(self, value):
        ip = ipaddress.IPv4Address(value)
        if not ip.is_private or ip.is_loopback or ip.is_multicast or ip.is_unspecified:
            raise ValueError('Use a private LAN screen address')
        with self.lock:
            self.screens.setdefault(str(ip), {'ip': str(ip)})

    def discover(self):
        with socket.socket(socket.AF_INET, socket.SOCK_DGRAM) as sock:
            sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
            sock.bind(('', 36660))
            sock.settimeout(1)
            while not self.stop.is_set():
                try:
                    packet, sender = sock.recvfrom(128)
                    if len(packet) != 24:
                        continue
                    magic, group, node, touch = struct.unpack('<I4sQQ', packet)
                    if magic == 0x31574150 and group in self.groups and node:
                        self.add(sender[0])
                except socket.timeout:
                    pass
                except (ValueError, OSError):
                    if self.stop.is_set():
                        return

    def read(self):
        with self.lock:
            return [dict(v) for v in self.screens.values()]

    def poll(self):
        while not self.stop.is_set():
            for screen in self.read():
                try:
                    with urllib.request.urlopen('http://'+screen['ip']+':36661/device', timeout=2) as response:
                        state = json.loads(response.read(4096))
                    screen.update({k: state[k] for k in ('id', 'version', 'leader', 'upstream', 'uptime_ms')})
                    screen.pop('error', None)
                except (OSError, ValueError, KeyError) as exc:
                    screen['error'] = str(exc)
                with self.lock:
                    self.screens[screen['ip']] = screen
            self.stop.wait(3)

    def action(self, ip, operation):
        if operation not in ('reboot', 'update'):
            raise ValueError('Unknown screen action')
        with self.lock:
            if ip not in self.screens:
                raise ValueError('Discover or add the screen first')
        body = self.digest.encode('ascii') if operation == 'update' else b''
        request = urllib.request.Request(f'http://{ip}:36661/manage/{operation}', body, method='POST')
        with urllib.request.urlopen(request, timeout=4) as response:
            return json.loads(response.read(4096))


def make_handler(fleet):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            pass

        def send(self, code, data, kind='application/json'):
            if not isinstance(data, bytes):
                data = json.dumps(data).encode('utf-8')
            self.send_response(code)
            self.send_header('Content-Type', kind)
            self.send_header('Content-Length', str(len(data)))
            self.send_header('Cache-Control', 'no-store')
            self.end_headers()
            self.wfile.write(data)

        def local(self):
            names = {'localhost', '127.0.0.1', '::1', socket.gethostname().casefold(), socket.getfqdn().casefold()}
            names.update(socket.inet_ntoa(group) for group in fleet.groups)
            try:
                host = urlsplit('http://' + self.headers.get('Host', ''))
                return (ipaddress.ip_address(self.client_address[0]).is_loopback
                        and host.hostname in names and host.port == self.server.server_port)
            except ValueError:
                return False

        def do_GET(self):
            path = self.path.partition('?')[0]
            if path == '/firmware':
                if self.client_address[0] not in {s['ip'] for s in fleet.read()}:
                    self.send(403, {'error': 'Unknown screen'}); return
                self.send(200, fleet.image, 'application/octet-stream'); return
            if not self.local():
                self.send(403, {'error': 'Open the fleet controls on the PAFPlayer PC'}); return
            if path in ('/', '/screens'):
                self.send(200, PAGE.encode(), 'text/html; charset=utf-8')
            elif path == '/api/fleet':
                self.send(200, {'screens': fleet.read(), 'release': fleet.version, 'token': fleet.token})
            else:
                self.send(404, {'error': 'Unknown route'})

        def do_POST(self):
            try:
                if not self.local() or not secrets.compare_digest(self.headers.get('X-PAF-Fleet-Token', ''), fleet.token):
                    self.send(403, {'error': 'Fleet token required'}); return
                origin = self.headers.get('Origin')
                if origin and origin != 'http://' + self.headers.get('Host', ''):
                    self.send(403, {'error': 'Cross-origin request rejected'}); return
                size = int(self.headers.get('Content-Length', 0))
                if not 0 < size <= 1024:
                    raise ValueError('Invalid request length')
                body = json.loads(self.rfile.read(size))
                if self.path == '/api/fleet/add':
                    fleet.add(body['ip']); result = {'accepted': True}
                elif self.path == '/api/fleet/action':
                    result = fleet.action(body['ip'], body['operation'])
                else:
                    self.send(404, {'error': 'Unknown route'}); return
                self.send(200, result)
            except (ValueError, KeyError, TypeError) as exc:
                self.send(400, {'error': str(exc)})
            except OSError as exc:
                self.send(502, {'error': str(exc)})
    return Handler


_service_lock = threading.Lock()
_service = None


def ensure_server(root):
    """Start controls on demand without replacing the player's HTTP server."""
    global _service
    with _service_lock:
        if _service is not None:
            return 'http://127.0.0.1:36662/screens'
        try:
            with urllib.request.urlopen('http://127.0.0.1:36662/api/fleet', timeout=1) as response:
                if 'release' in json.loads(response.read(8192)):
                    return 'http://127.0.0.1:36662/screens'
        except (OSError, ValueError):
            pass
        images = list((Path(root)/'integrations/waveshare-7b/releases').glob('PAFPlayer_Waveshare_7B_v*_app.bin'))
        def version(path):
            return tuple(map(int, path.name.split('_v')[1].split('_app')[0].split('.')))
        if not images:
            raise ValueError('Place an app-only Waveshare firmware image in integrations/waveshare-7b/releases first')
        image = max(images, key=version)
        fleet = Fleet(image, '.'.join(map(str, version(image))), None)
        server = ThreadingHTTPServer(('0.0.0.0', 36662), make_handler(fleet))
        _service = (fleet, server)
        for worker in (fleet.discover, fleet.poll, server.serve_forever):
            threading.Thread(target=worker, daemon=True).start()
        return 'http://127.0.0.1:36662/screens'


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--version', required=True)
    parser.add_argument('--pc-ip', required=True)
    parser.add_argument('--screen', action='append', default=[])
    args = parser.parse_args()
    fleet = Fleet(args.image, args.version, args.pc_ip, args.screen)
    for worker in (fleet.discover, fleet.poll):
        threading.Thread(target=worker, daemon=True).start()
    server = ThreadingHTTPServer(('0.0.0.0', 36662), make_handler(fleet))
    print('Fleet controls: http://127.0.0.1:36662/screens', flush=True)
    try:
        server.serve_forever()
    finally:
        fleet.stop.set()
        server.server_close()


if __name__ == '__main__':
    main()
