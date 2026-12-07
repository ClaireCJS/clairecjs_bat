import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from PAFPlayer_playlist_window import read_art_preview


class TagEditorFolderArtTests(unittest.TestCase):
    def test_external_cover_jpg_is_used_and_identified(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            audio=root/'song.flac'
            audio.write_bytes(b'audio placeholder')
            (root/'cover.jpg').write_bytes(b'folder artwork')
            with patch('PAFPlayer_playlist_window.read_audio_art',return_value=(None,None)):
                data,mime,source=read_art_preview(audio)
        self.assertEqual(b'folder artwork',data)
        self.assertEqual('image/jpeg',mime)
        self.assertEqual('External file · cover.jpg',source)

    def test_embedded_cover_takes_precedence(self):
        with tempfile.TemporaryDirectory() as folder:
            root=Path(folder)
            audio=root/'song.flac'
            audio.write_bytes(b'audio placeholder')
            (root/'cover.jpg').write_bytes(b'external artwork')
            with patch('PAFPlayer_playlist_window.read_audio_art',return_value=(b'embedded artwork','image/png')):
                result=read_art_preview(audio)
        self.assertEqual((b'embedded artwork','image/png','Embedded cover'),result)

    def test_no_art_returns_empty_preview_state(self):
        with tempfile.TemporaryDirectory() as folder:
            audio=Path(folder)/'song.flac'
            audio.write_bytes(b'audio placeholder')
            with patch('PAFPlayer_playlist_window.read_audio_art',return_value=(None,None)):
                result=read_art_preview(audio)
        self.assertEqual((None,None,None),result)


if __name__=='__main__':
    unittest.main()
