"""Synthetic races where another actor has already restored a name."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_external_recovery", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class ExternalRecoveryTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="audit_external_recovery_synthetic_"))
        self.folder = self.root / "album"
        self.folder.mkdir()
        self.audio = self.folder / "old.flac"
        self.lyrics = self.folder / "old.lrc"
        self.audio.write_bytes(b"synthetic audio")
        self.lyrics.write_bytes(b"synthetic lyrics")
        self.finding = {"path": "album", "details": {"renames": [
            {"before": "album/old.flac", "after": "album/new.flac"},
            {"before": "album/old.lrc", "after": "album/new.lrc"}]}}

    def tearDown(self):
        print(f"Synthetic fixtures retained: {self.root}")

    def test_finalized_file_already_restored_by_another_actor(self):
        real = audit.tracked_rename
        calls = 0
        def rename(source, destination):
            nonlocal calls
            calls += 1
            if calls == 4:
                (self.folder / "new.flac").rename(self.audio)
                raise OSError("synthetic finalization failure")
            return real(source, destination)
        with patch.object(audit, "tracked_rename", side_effect=rename):
            with self.assertRaises(OSError):
                audit.apply_redundant_album_artist_filename_group(self.root, self.finding)
        self.assertEqual(b"synthetic audio", self.audio.read_bytes())
        self.assertEqual(b"synthetic lyrics", self.lyrics.read_bytes())

    def test_staged_file_already_restored_by_another_actor(self):
        real = audit.tracked_rename
        calls = 0
        def rename(source, destination):
            nonlocal calls
            calls += 1
            if calls == 2:
                next(self.folder.glob(".audit_music_batch-rename-*.tmp")).rename(self.audio)
                raise OSError("synthetic staging failure")
            return real(source, destination)
        with patch.object(audit, "tracked_rename", side_effect=rename):
            with self.assertRaises(OSError):
                audit.apply_redundant_album_artist_filename_group(self.root, self.finding)
        self.assertEqual(b"synthetic audio", self.audio.read_bytes())
        self.assertEqual(b"synthetic lyrics", self.lyrics.read_bytes())


if __name__ == "__main__":
    unittest.main()
