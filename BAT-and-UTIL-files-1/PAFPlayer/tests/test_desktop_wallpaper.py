"""Exercise monitor composition and restoration without changing the desktop."""
import copy
import io
import json
from pathlib import Path
import sys
import types
import unittest
from unittest.mock import patch

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

import PAFPlayer_desktop_wallpaper as wallpaper
import PAFPlayer_tray_machine as machine


class MemorySettings:
    def __init__(self):
        self.values = {}

    def read_wallpaper_value(self, name, default):
        return copy.deepcopy(self.values.get(name, default))

    def write_wallpaper_value(self, name, value):
        self.values[name] = copy.deepcopy(value)

    def options(self):
        return {'album_wallpaper': True}

    def set_option(self, name, enabled):
        self.values[name] = enabled

    def wallpaper_lease(self):
        return '', ''


class Desktop:
    def __init__(self):
        self.paths = {'Primary': 'cover-original.bmp', 'Secondary': 'second-original.bmp'}
        self.order = (('Primary', 0, 0, 160, 120), ('Secondary', -100, 0, 100, 140))
        self.style = 5
        self.failure = None

    def monitors(self):
        return self.order

    def get(self, monitor):
        return self.paths[monitor]

    def set(self, monitor, path):
        if self.failure == (monitor, path):
            raise OSError('Simulated Windows wallpaper error')
        self.paths[monitor] = path

    def position(self):
        return self.style

    def set_position(self, style):
        self.style = style

    def enabled(self):
        return True

    def slideshow(self):
        return None


def picture(color, size=(90, 90)):
    from PIL import Image
    buffer = io.BytesIO()
    Image.new('RGB', size, color).save(buffer, format='PNG')
    return buffer.getvalue()


class DesktopRenderingTests(unittest.TestCase):
    def test_ranked_art_and_neutral_defaults(self):
        from PIL import Image
        config = wallpaper.preferences()
        red, green, blue = picture('red'), picture('lime'), picture('blue')
        gallery, ranks = wallpaper.prepare_gallery(
            {'cover': red, 'back': green, 'disc': blue}, (blue, red, green), config)
        for index, expected in enumerate(((255, 0, 0), (0, 255, 0), (0, 0, 255))):
            bitmap = wallpaper.render_wallpaper(gallery, ranks, (160, 100), index, 3, config)
            with Image.open(io.BytesIO(bitmap)) as image:
                self.assertEqual((160, 100), image.size)
                self.assertEqual(expected, image.getpixel((80, 50)))
                self.assertNotEqual(expected, image.getpixel((15, 50)))

    def test_same_art_crops_from_opposite_edges(self):
        from PIL import Image
        source = Image.new('RGB', (80, 160), 'red')
        source.paste('blue', (0, 80, 80, 160))
        buffer = io.BytesIO()
        source.save(buffer, format='PNG')
        config = wallpaper.preferences({'layout': 'width', 'crop': 'alternate'})
        gallery, ranks = wallpaper.prepare_gallery({}, (buffer.getvalue(),), config)
        for index, expected in enumerate(((255, 0, 0), (0, 0, 255))):
            bitmap = wallpaper.render_wallpaper(gallery, ranks, (80, 60), index, 2, config)
            with Image.open(io.BytesIO(bitmap)) as image:
                self.assertEqual(expected, image.getpixel((40, 30)))

    def test_tiny_scale_tiles_and_extreme_crop_remain_bounded(self):
        from PIL import Image
        config = wallpaper.preferences({'scale': .001, 'tiling': 'all'})
        gallery, ranks = wallpaper.prepare_gallery({}, (picture('red'), picture('blue')), config)
        data = wallpaper.render_wallpaper(gallery, ranks, (240, 180), 0, 1, config)
        with Image.open(io.BytesIO(data)) as image:
            self.assertEqual({(255, 0, 0), (0, 0, 255)}, set(image.getdata()))
        config = wallpaper.preferences({'scale': 10, 'layout': 'width'})
        data = wallpaper.render_wallpaper(gallery, ranks, (240, 180), 0, 1, config)
        with Image.open(io.BytesIO(data)) as image:
            self.assertEqual((240, 180), image.size)


class DesktopRestoreTests(unittest.TestCase):
    def setUp(self):
        self.desktop = Desktop()
        self.saved = MemorySettings()
        self.prior = dict(self.desktop.paths)
        red, green = picture('red'), picture('lime')
        self.server = types.SimpleNamespace(
            desktop_art_snapshot=lambda generation: ({'cover': red, 'back': green}, (red, green)),
            snapshot=lambda: {'track': {'path': 'song'}, 'playing': True, 'art_count': 2, 'art_generation': 1})
        self.cache = patch.object(machine, 'cache_bitmap', side_effect=[Path('p.bmp'), Path('s.bmp')])
        self.cache.start()
        self.addCleanup(self.cache.stop)
        recycle = patch.object(machine, 'recycle_cached')
        recycle.start()
        self.addCleanup(recycle.stop)

    def worker(self):
        worker = machine.TrayMachineEffects(self.server, types.SimpleNamespace(owns=lambda: True),
                                            lambda: None, settings=self.saved)
        worker.desktop_settings = self.saved
        worker._claim_wallpaper = lambda: True
        worker._release_wallpaper = lambda: None
        return worker

    def apply(self, worker):
        return worker._apply_monitors(worker._key(self.server.snapshot()), self.desktop,
                                      self.desktop.monitors(), wallpaper.preferences())

    def test_restore_each_original_after_new_worker(self):
        self.assertTrue(self.apply(self.worker()))
        self.assertEqual({'Primary': 'p.bmp', 'Secondary': 's.bmp'}, self.desktop.paths)
        self.assertEqual(2, self.desktop.style)
        self.worker()._restore_monitors(self.desktop, self.desktop.monitors())
        self.assertEqual(self.prior, self.desktop.paths)
        self.assertEqual(5, self.desktop.style)
        self.assertEqual({}, self.saved.values['MonitorWallpaperLease'])

    def test_partial_failure_is_recoverable_from_saved_journal(self):
        self.desktop.failure = ('Secondary', 's.bmp')
        with self.assertRaises(OSError):
            self.apply(self.worker())
        self.assertEqual(self.prior['Secondary'], self.desktop.paths['Secondary'])
        self.worker()._restore_monitors(self.desktop, self.desktop.monitors())
        self.assertEqual(self.prior, self.desktop.paths)
        self.assertEqual(5, self.desktop.style)

    def test_detached_monitor_is_retried_and_manual_change_is_preserved(self):
        self.assertTrue(self.apply(self.worker()))
        self.desktop.paths['Primary'] = 'user-changed.bmp'
        self.worker()._restore_monitors(self.desktop, self.desktop.monitors()[:1])
        self.assertIn('Secondary', self.saved.values['MonitorWallpaperLease']['monitors'])
        self.worker()._restore_monitors(self.desktop, self.desktop.monitors())
        self.assertEqual('user-changed.bmp', self.desktop.paths['Primary'])
        self.assertEqual(self.prior['Secondary'], self.desktop.paths['Secondary'])
        self.assertEqual({}, self.saved.values['MonitorWallpaperLease'])


class DesktopWebTests(unittest.TestCase):
    def test_config_saves_enabled_layout_and_profiles(self):
        from PAFPlayer_desktop_wallpaper_web import handle

        settings = MemorySettings()
        owner = types.SimpleNamespace(workflows=object())
        responses = []
        def request(body):
            data = json.dumps(body).encode()
            handler = types.SimpleNamespace(
                command='POST', rfile=io.BytesIO(data),
                headers={'Content-Length': str(len(data)), 'X-PAF-Desktop': '1'},
                _json=lambda status, output: responses.append((status, output)))
            self.assertTrue(handle(handler, owner, '/api/desktop-background'))
            self.assertEqual(200, responses[-1][0], responses[-1][1])
            return responses[-1][1]
        with patch('PAFPlayer_desktop_wallpaper_web.MachineSettings', return_value=settings), \
             patch('PAFPlayer_web_workflows.authorized', return_value=True), \
             patch('PAFPlayer_desktop_wallpaper_web.DesktopWallpaper', side_effect=OSError('No test desktop')):
            request({'operation': 'save-profile', 'name': 'Fit', 'config': {'layout': 'fit'}})
            data = request({'operation': 'apply', 'enabled': True,
                            'config': {'layout': 'height', 'scale': .005, 'edge': 'mirror'}})
            self.assertEqual(.005, data['config']['scale'])
            self.assertEqual('height', settings.values['WallpaperLayout']['layout'])
            self.assertTrue(settings.values['album_wallpaper'])
            request({'operation': 'load-profile', 'name': 'Fit'})
            self.assertEqual('fit', settings.values['WallpaperLayout']['layout'])

    def test_remote_monitor_render_is_generation_checked(self):
        from PIL import Image
        import PAFPlayer_track_details

        role = types.SimpleNamespace(identity='owner', owns=lambda: True)
        cover, back = picture('red'), picture('lime')
        server = types.SimpleNamespace(
            workflows=types.SimpleNamespace(instance=role),
            desktop_art_snapshot=lambda generation: ({'cover': cover, 'back': back}, (cover, back)),
            desktop_art_available=lambda generation: generation == 6)
        responses = []
        handler = types.SimpleNamespace(
            path='/api/track-details/wallpaper?generation=6&width=240&height=180&identity=owner&monitor=1&monitors=2',
            _json=lambda status, data: responses.append((status, data)),
            _send=lambda status, data, _mime: responses.append((status, data)))
        PAFPlayer_track_details.handle(handler, server, '/api/track-details/wallpaper', None)
        self.assertEqual(200, responses[-1][0])
        with Image.open(io.BytesIO(responses[-1][1])) as image:
            self.assertEqual((0, 255, 0), image.getpixel((120, 90)))
        handler.path = handler.path.replace('generation=6', 'generation=5')
        PAFPlayer_track_details.handle(handler, server, '/api/track-details/wallpaper', None)
        self.assertEqual(404, responses[-1][0])


if __name__ == '__main__':
    unittest.main()

