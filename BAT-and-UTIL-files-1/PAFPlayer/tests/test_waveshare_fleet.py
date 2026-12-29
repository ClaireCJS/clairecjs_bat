"""Focused fleet API checks, without changing a real screen."""
import importlib.util
import json
from pathlib import Path
import threading
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]/'src'))
import unittest
from unittest.mock import patch, MagicMock
import urllib.request
import urllib.error
from http.server import ThreadingHTTPServer

spec = importlib.util.spec_from_file_location('fleet', Path(__file__).resolve().parents[1]/'src/PAFPlayer_waveshare_fleet.py')
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)


class FleetTests(unittest.TestCase):
    def setUp(self):
        with patch.object(Path, 'read_bytes', return_value=b'\xe9app-only-test'):
            self.fleet = module.Fleet('unused.bin', 'test', '192.168.87.72', ['192.168.87.100'])

    def test_rejects_non_lan_and_arbitrary_destinations(self):
        for value in ('127.0.0.1', '8.8.8.8', '0.0.0.0', '192.168.1.2/path'):
            with self.assertRaises(ValueError): self.fleet.add(value)
        with self.assertRaises(ValueError): self.fleet.action('192.168.87.99', 'reboot')

    def test_update_sends_exact_release_digest(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'{"accepted":true}'
        with patch.object(module.urllib.request, 'urlopen', return_value=response) as open_url:
            self.assertTrue(self.fleet.action('192.168.87.100', 'update')['accepted'])
            request = open_url.call_args.args[0]
            self.assertEqual(request.full_url, 'http://192.168.87.100:36661/manage/update')
            self.assertEqual(request.data, self.fleet.digest.encode('ascii'))
            self.assertEqual(request.method, 'POST')

    def test_reboot_has_no_settings_payload(self):
        response = MagicMock()
        response.__enter__.return_value.read.return_value = b'{"accepted":true}'
        with patch.object(module.urllib.request, 'urlopen', return_value=response) as open_url:
            self.fleet.action('192.168.87.100', 'reboot')
            self.assertEqual(open_url.call_args.args[0].data, b'')

    def test_http_controls_require_token_and_same_origin(self):
        server = ThreadingHTTPServer(('127.0.0.1', 0), module.make_handler(self.fleet))
        thread = threading.Thread(target=server.serve_forever, daemon=True); thread.start()
        base = 'http://127.0.0.1:'+str(server.server_port)
        try:
            state = json.load(urllib.request.urlopen(base+'/api/fleet'))
            self.assertEqual(state['release'], 'test')
            with self.assertRaises(urllib.error.HTTPError) as caught:
                urllib.request.urlopen(urllib.request.Request(base+'/api/fleet', headers={'Host':'evil.invalid:'+str(server.server_port)}))
            self.assertEqual(caught.exception.code, 403)
            page=urllib.request.urlopen(base+'/screens').read().decode()
            self.assertIn('Capture all screens', page)
            self.assertLess(page.index('id="find"'),page.index('id="address"'))
            body = json.dumps({'ip':'192.168.87.101'}).encode()
            for headers in ({}, {'X-PAF-Fleet-Token':self.fleet.token,'Origin':'http://evil.invalid'}):
                with self.assertRaises(urllib.error.HTTPError) as caught:
                    urllib.request.urlopen(urllib.request.Request(base+'/api/fleet/add', body, headers))
                self.assertEqual(caught.exception.code, 403)
            request = urllib.request.Request(base+'/api/fleet/add', body, {'X-PAF-Fleet-Token':self.fleet.token,'Origin':base})
            with patch.object(self.fleet, 'probe', return_value={'ip':'192.168.87.101','error':'Offline'}):
                self.assertTrue(json.load(urllib.request.urlopen(request))['accepted'])
            self.assertEqual(len(self.fleet.read()), 2)
            with self.assertRaises(urllib.error.HTTPError) as caught:
                urllib.request.urlopen(base+'/firmware')
            self.assertEqual(caught.exception.code, 403)
        finally:
            server.shutdown(); server.server_close(); thread.join()


if __name__ == '__main__':
    unittest.main()
