"""Exercise unreachable legacy branches without updating any playlist.

Production keeps PLAYLIST_EXTS empty. Tests temporarily substitute that
constant and mock *all* playlist writes and backups. Synthetic bytes on disk
remain unchanged in every case.
"""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_legacy_transaction_mock", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class LegacyTransactionMockTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="audit_legacy_mock_synthetic_"))
        self.folder = self.root / "album"
        self.folder.mkdir()
        self.audio = self.folder / "old.flac"
        self.playlist = self.folder / "synthetic.m3u"
        self.audio.write_bytes(b"synthetic audio")
        self.playlist.write_bytes(b"old.flac\n")
        self.finding = {"path": "album", "details": {"renames": [
            {"before": "album/old.flac", "after": "album/new.flac"}]}}

    def tearDown(self):
        self.assertEqual(b"old.flac\n", self.playlist.read_bytes())
        print(f"Synthetic fixtures retained: {self.root}")

    def test_mocked_legacy_update_completes_without_writing_playlist(self):
        with patch.object(audit, "PLAYLIST_EXTS", {".m3u"}), \
             patch.object(audit, "backup_before_inline_replacement", return_value=self.root / "not-created"), \
             patch.object(Path, "write_text", return_value=0) as write:
            actions = audit.apply_redundant_album_artist_filename_group(self.root, self.finding)
        self.assertTrue(any(a.startswith("updated_playlists:") for a in actions))
        self.assertEqual(1, write.call_count)
        self.assertEqual(b"synthetic audio", (self.folder / "new.flac").read_bytes())

    def test_mocked_playlist_error_rolls_back_audio_without_writing_playlist(self):
        with patch.object(audit, "PLAYLIST_EXTS", {".m3u"}), \
             patch.object(audit, "backup_before_inline_replacement", return_value=self.root / "not-created"), \
             patch.object(Path, "write_text", side_effect=[OSError("synthetic"), 0]):
            with self.assertRaises(OSError):
                audit.apply_redundant_album_artist_filename_group(self.root, self.finding)
        self.assertEqual(b"synthetic audio", self.audio.read_bytes())

    def test_mocked_playlist_restore_error_is_reported(self):
        with patch.object(audit, "PLAYLIST_EXTS", {".m3u"}), \
             patch.object(audit, "backup_before_inline_replacement", return_value=self.root / "not-created"), \
             patch.object(Path, "write_text", side_effect=[OSError("synthetic"), OSError("restore")]):
            with self.assertRaisesRegex(RuntimeError, "rollback was incomplete.*synthetic.m3u"):
                audit.apply_redundant_album_artist_filename_group(self.root, self.finding)
        self.assertEqual(b"synthetic audio", self.audio.read_bytes())

    def test_mocked_unrelated_playlist_requires_no_update(self):
        with patch.object(audit, "PLAYLIST_EXTS", {".m3u"}), \
             patch.object(audit, "read_text_and_encoding", return_value=("different.flac\n", "utf-8")), \
             patch.object(audit, "backup_before_inline_replacement") as backup, \
             patch.object(Path, "write_text") as write:
            actions = audit.apply_redundant_album_artist_filename_group(self.root, self.finding)
        backup.assert_not_called()
        write.assert_not_called()
        self.assertFalse(any(a.startswith("updated_playlists:") for a in actions))
        self.assertEqual(b"synthetic audio", (self.folder / "new.flac").read_bytes())


if __name__ == "__main__":
    unittest.main()
