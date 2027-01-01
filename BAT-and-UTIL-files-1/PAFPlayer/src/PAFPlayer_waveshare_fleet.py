"""LAN fleet controls; runnable alongside an already-running PAFPlayer."""
from __future__ import annotations

import argparse
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime
import re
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

from PAFPlayer_waveshare_panel import PAGE, framebuffer_png


class Fleet:
    def __init__(self, image, version, group, seeds=(), log_dir=None, http_port=36662):
        self.http_port = int(http_port)
        self.image_path = Path(image)
        self.image = self.image_path.read_bytes()
        if not self.image or self.image[0] != 0xE9:
            raise ValueError('Expected an ESP32 app-only image')
        actual = self.image[48:80].split(b'\0', 1)[0].decode('ascii', 'ignore') if self.image[32:36] == bytes.fromhex('3254cdab') else ''
        if actual and actual != version:
            raise ValueError(f'Firmware image reports {actual}, not the requested {version}')
        self.digest = hashlib.sha256(self.image).hexdigest()
        self.version = version
        self.groups = {socket.inet_aton(str(ipaddress.IPv4Address(group)))} if group else {
            socket.inet_aton(row[4][0]) for row in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)
        }
        self.token = secrets.token_urlsafe(32)
        self.lock = threading.Lock()
        self.screens = {}
        self.stop = threading.Event()
        self.changed = threading.Event()
        self.log_dir = Path(log_dir) if log_dir else None
        self.log_lock = threading.Lock()
        self.seen_boots = {}
        self.pending_images = {}
        self.screenshot_slots = threading.BoundedSemaphore(2)
        for seed in seeds:
            self.add(seed)

    def add(self, value):
        ip = ipaddress.IPv4Address(value)
        if not ip.is_private or ip.is_loopback or ip.is_multicast or ip.is_unspecified:
            raise ValueError('Use a private LAN screen address')
        with self.lock:
            self.screens.setdefault(str(ip), {'ip': str(ip)})
        self.changed.set()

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

    def refresh_groups(self):
        addresses = {socket.inet_aton(row[4][0]) for row in socket.getaddrinfo(socket.gethostname(), None, socket.AF_INET)}
        with self.lock:
            self.groups.update(addresses)

    def refresh_image(self):
        def number(path):
            found = re.fullmatch(r'PAFPlayer_Waveshare_7B_v(\d+)\.(\d+)\.(\d+)_app\.bin', path.name)
            return tuple(map(int, found.groups())) if found else (0, 0, 0)
        candidates = list(self.image_path.parent.glob('PAFPlayer_Waveshare_7B_v*_app.bin'))
        if not candidates: return
        candidate = max(candidates, key=number)
        version = '.'.join(map(str, number(candidate)))
        if number(candidate) <= tuple(int(x) for x in self.version.split('.')): return
        data = candidate.read_bytes()
        if not data or data[0] != 0xE9: return
        actual = data[48:80].split(b'\0',1)[0].decode('ascii','ignore') if data[32:36] == bytes.fromhex('3254cdab') else version
        if actual != version: return
        with self.lock:
            self.image_path, self.image, self.version, self.digest = candidate, data, version, hashlib.sha256(data).hexdigest()

    def firmware_for(self, ip):
        with self.lock:
            selected = self.pending_images.get(ip)
            if selected and selected[0] > time.monotonic(): return selected[1]
            return self.image

    def note_boot(self, state, previous):
        if not state.get('boot_count'): return
        marker = (state.get('boot_count'), state.get('boot_reason'), state.get('version'))
        key = state['ip']
        changed = previous.get('boot_count') != state.get('boot_count') or state.get('uptime_ms',0) < previous.get('uptime_ms',0)
        if self.seen_boots.get(key) == marker or not changed: return
        self.seen_boots[key] = marker
        reason = state.get('boot_reason') or 'Reason unavailable on this firmware'
        message = f"Display {key} ({state.get('id','unknown ID')}) boot {state['boot_count']}: {reason}"
        if self.log_dir:
            self.log_dir.mkdir(parents=True, exist_ok=True)
            now = datetime.now().astimezone()
            record = {'time':now.isoformat(),'screen':key,'id':state.get('id'),'firmware':state.get('version'),
                      'boot_count':state['boot_count'],'reason':reason,'message':message}
            with self.log_lock, (self.log_dir/('waveshare-reboots-'+now.strftime('%Y%m%d')+'.jsonl')).open('a',encoding='utf-8') as log:
                log.write(json.dumps(record,ensure_ascii=False)+'\n')

    def probe(self, ip):
        with self.lock: previous = dict(self.screens[ip])
        screen = dict(previous)
        try:
            with urllib.request.urlopen('http://'+ip+':36661/device', timeout=2) as response:
                state = json.loads(response.read(4096))
            if not {'id','version','leader','upstream','uptime_ms'}.issubset(state): raise ValueError('The address did not return a Waveshare device status')
            screen.update({k: state[k] for k in ('id','version','leader','upstream','uptime_ms','boot_count','boot_reason') if k in state})
            screen['last_seen'] = time.time()
            screen.pop('error', None)
            self.note_boot(screen, previous)
        except (OSError, ValueError, KeyError) as exc:
            screen['error'] = str(exc)
        with self.lock: self.screens[ip] = screen
        return screen

    def scan(self):
        self.refresh_groups()
        if not self.read(): self.changed.wait(1.5)
        self.changed.clear()
        addresses = [s['ip'] for s in self.read()]
        with ThreadPoolExecutor(max_workers=3) as executor:
            list(executor.map(self.probe, addresses))
        return self.read()

    def poll(self):
        while not self.stop.is_set():
            self.refresh_groups()
            addresses = [s['ip'] for s in self.read()]
            with ThreadPoolExecutor(max_workers=3) as executor:
                list(executor.map(self.probe, addresses))
            self.stop.wait(3)

    def action(self, ip, operation, target_version=None):
        if operation not in ('reboot', 'update'): raise ValueError('Unknown screen action')
        self.refresh_image()
        with self.lock:
            if ip not in self.screens: raise ValueError('Discover or add the screen first')
            installed = self.screens[ip].get('version')
            if operation == 'update' and target_version is not None and target_version != self.version:
                raise ValueError('The available firmware changed. Refresh and confirm the new target version.')
            target, digest = self.version, self.digest
            if operation == 'update': self.pending_images[ip] = (time.monotonic()+180, self.image)
        body = digest.encode('ascii') if operation == 'update' else b''
        request = urllib.request.Request(f'http://{ip}:36661/manage/{operation}', body, method='POST',
            headers={'X-PAF-Firmware-Port':str(self.http_port)})
        with urllib.request.urlopen(request, timeout=4) as response: result = json.loads(response.read(4096))
        result.update({'ip':ip,'operation':operation,'from_version':installed,'target_version':target if operation=='update' else installed})
        return result

    def screenshot(self, ip):
        with self.lock:
            if ip not in self.screens: raise ValueError('Discover or add the screen first')
        with self.screenshot_slots:
            request = urllib.request.Request(f'http://{ip}:36661/manage/screenshot', b'', method='POST')
            try:
                with urllib.request.urlopen(request, timeout=4) as response:
                    if not json.loads(response.read(4096)).get('accepted'): raise ValueError('The screen did not accept the screenshot request')
            except urllib.error.HTTPError as exc:
                if exc.code == 404: raise ValueError('Screenshots require Waveshare firmware v1.0.52 or later') from exc
                raise
            with urllib.request.urlopen(f'http://{ip}:36661/screen', timeout=15) as response:
                pixels = response.read(1024*600*2+1)
            return framebuffer_png(pixels)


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
                self.send(200, fleet.firmware_for(self.client_address[0]), 'application/octet-stream'); return
            if not self.local():
                self.send(403, {'error': 'Open the fleet controls on the PAFPlayer PC'}); return
            if path in ('/', '/screens'):
                self.send(200, PAGE.encode(), 'text/html; charset=utf-8')
            elif path == '/api/fleet':
                fleet.refresh_image()
                self.send(200, {'screens': fleet.read(), 'release': fleet.version, 'token': fleet.token, 'ui_version':2})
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
                    fleet.add(body['ip']); screen = fleet.probe(body['ip']); result = {'accepted':True,'found':not bool(screen.get('error')),'screen':screen}
                elif self.path == '/api/fleet/action':
                    result = fleet.action(body['ip'], body['operation'], body.get('target_version'))
                elif self.path == '/api/fleet/discover':
                    screens = fleet.scan(); result = {'screens':screens,'found':sum(not bool(s.get('error')) for s in screens)}
                elif self.path == '/api/fleet/screenshot':
                    self.send(200, fleet.screenshot(body['ip']), 'image/png'); return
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
            return f'http://127.0.0.1:{_service[0].http_port}/screens'
        for port in (36662,36663):
            try:
                with urllib.request.urlopen(f'http://127.0.0.1:{port}/api/fleet',timeout=.5) as response:
                    if json.loads(response.read(16384)).get('ui_version') == 2:
                        return f'http://127.0.0.1:{port}/screens'
            except (OSError,ValueError): pass
        images = list((Path(root)/'integrations/waveshare-7b/releases').glob('PAFPlayer_Waveshare_7B_v*_app.bin'))
        def version(path):
            return tuple(map(int, path.name.split('_v')[1].split('_app')[0].split('.')))
        if not images:
            raise ValueError('Place an app-only Waveshare firmware image in integrations/waveshare-7b/releases first')
        image = max(images, key=version)
        fleet = Fleet(image, '.'.join(map(str, version(image))), None, log_dir=Path(root)/'runtime/logs')
        server = None
        for port in (36662,36663):
            try:
                server = ThreadingHTTPServer(('0.0.0.0', port), make_handler(fleet)); fleet.http_port=port; break
            except OSError: pass
        if server is None: raise OSError('Both Waveshare control ports are busy')
        _service = (fleet, server)
        for worker in (fleet.discover, fleet.poll, server.serve_forever):
            threading.Thread(target=worker, daemon=True).start()
        return f'http://127.0.0.1:{fleet.http_port}/screens'


def request_update(root, ip):
    """Accept a request from one display and ask the local fleet service to update it."""
    address = ipaddress.IPv4Address(ip)
    if not address.is_private or address.is_loopback or address.is_multicast or address.is_unspecified:
        raise ValueError('The requesting display must have a private LAN address')
    location = ensure_server(root)
    port = urlsplit(location).port
    base = f'http://127.0.0.1:{port}'
    with urllib.request.urlopen(base + '/api/fleet', timeout=2) as response:
        state = json.loads(response.read(16384))
    token = state.get('token')
    if not isinstance(token, str) or not token:
        raise ValueError('The Waveshare fleet service did not provide its control token')
    headers = {'Content-Type': 'application/json', 'X-PAF-Fleet-Token': token}
    known = {str(row.get('ip')) for row in state.get('screens', [])}
    def post(path, payload):
        request = urllib.request.Request(base + path, json.dumps(payload).encode('utf-8'),
                                         headers=headers, method='POST')
        with urllib.request.urlopen(request, timeout=5) as response:
            return json.loads(response.read(4096))
    if str(address) not in known:
        post('/api/fleet/add', {'ip': str(address)})
    result = post('/api/fleet/action', {'ip': str(address), 'operation': 'update',
                                        'target_version': state.get('release')})
    if not result.get('accepted'):
        raise ValueError('The display did not accept the firmware update request')
    return {'accepted': True, 'ip': str(address), 'target_version': result.get('target_version')}

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--image', type=Path, required=True)
    parser.add_argument('--version', required=True)
    parser.add_argument('--pc-ip', required=True)
    parser.add_argument('--screen', action='append', default=[])
    parser.add_argument('--port',type=int,default=36662)
    parser.add_argument('--log-dir', type=Path, default=Path(__file__).resolve().parents[1]/'runtime/logs')
    args = parser.parse_args()
    fleet = Fleet(args.image, args.version, args.pc_ip, args.screen, args.log_dir, args.port)
    for worker in (fleet.discover, fleet.poll):
        threading.Thread(target=worker, daemon=True).start()
    server = ThreadingHTTPServer(('0.0.0.0', args.port), make_handler(fleet))
    print(f'Fleet controls: http://127.0.0.1:{args.port}/screens', flush=True)
    try:
        server.serve_forever()
    finally:
        fleet.stop.set()
        server.server_close()


if __name__ == '__main__':
    main()
