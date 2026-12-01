from pathlib import Path
from types import SimpleNamespace
import time
import unittest

import PAFPlayer as app
from PAFPlayer_instance import resolve_request


ROOT = Path(__file__).resolve().parents[1]


class DtsHdInputTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.folder = ROOT/'tests/runs'/('v792-dts-input-'+str(time.time_ns()))
        cls.folder.mkdir(parents=True)
        cls.tracks = [cls.folder/'side height.DTSHD', cls.folder/'surround.dts']
        for track in cls.tracks: track.write_bytes(b'Extension-resolution fixture, not encoded audio')
        (cls.folder/'unsupported.txt').write_text('Not audio',encoding='utf-8')
        cls.playlist = cls.folder/'surround.m3u8'
        cls.playlist.write_text('\n'.join(track.name for track in cls.tracks)+'\nunsupported.txt\n',encoding='utf-8')
        cls.runtime = SimpleNamespace(app=app)

    def test_direct_input_accepts_dts_hd_case_insensitively(self):
        for track in self.tracks:
            request = resolve_request(self.runtime,[str(track)])
            self.assertEqual([str(track.resolve())],request['paths'])

    def test_folder_input_keeps_dts_tracks_and_excludes_text(self):
        request = resolve_request(self.runtime,[str(self.folder)])
        self.assertEqual({str(track.resolve()) for track in self.tracks},set(request['paths']))

    def test_playlist_input_keeps_both_dts_formats(self):
        self.assertEqual(self.tracks,app.load_playlist(self.playlist,show_progress=False))
        request = resolve_request(self.runtime,[str(self.playlist)])
        self.assertEqual([str(track.resolve()) for track in self.tracks],request['paths'])

    def test_missing_file_and_unsupported_extension_still_fail(self):
        for path in [self.folder/'missing.dtshd',self.folder/'unsupported.txt']:
            with self.assertRaisesRegex(ValueError,'does not exist or is unsupported'):
                resolve_request(self.runtime,[str(path)])


if __name__=='__main__': unittest.main()
