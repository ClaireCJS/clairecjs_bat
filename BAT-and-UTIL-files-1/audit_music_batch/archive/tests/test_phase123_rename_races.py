"""Grouped-rename boundary, race, and rollback failure scenarios."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_rename_races", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class RenameRaceTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="audit_race_synthetic_"))
        self.folder = self.root / "album"
        self.folder.mkdir()
        self.audio = self.folder / "old.flac"
        self.lyrics = self.folder / "old.lrc"
        self.audio.write_bytes(b"synthetic")
        self.lyrics.write_bytes(b"synthetic lyrics")

    def tearDown(self):
        print(f"Synthetic fixtures retained: {self.root}")

    def test_destination_in_other_subfolder_is_rejected(self):
        finding = {"path": "album", "details": {"renames": [
            {"before": "album/old.flac", "after": "other/new.flac"}]}}
        with self.assertRaises(ValueError):
            audit.apply_redundant_album_artist_filename_group(self.root, finding)
        self.assertEqual(b"synthetic", self.audio.read_bytes())

    def test_source_disappearing_after_refresh_is_rejected(self):
        finding = {"path": "album", "details": {"renames": [
            {"before": "album/old.flac", "after": "album/new.flac"}]}}
        original = Path.is_file
        calls = 0
        def appears_once(path):
            nonlocal calls
            if path == self.audio:
                calls += 1
                if calls >= 2:
                    return False
            return original(path)
        with patch.object(Path, "is_file", appears_once):
            with self.assertRaises(FileNotFoundError):
                audit.apply_redundant_album_artist_filename_group(self.root, finding)
        self.assertEqual(b"synthetic", self.audio.read_bytes())

    def test_failed_rollback_does_not_erase_synthetic_data(self):
        finding = {"path": "album", "details": {"renames": [
            {"before": "album/old.flac", "after": "album/new.flac"},
            {"before": "album/old.lrc", "after": "album/new.lrc"}]}}
        real = audit.tracked_rename
        calls = 0
        def fail_finalize_and_rollback(source, dest):
            nonlocal calls
            calls += 1
            if calls in (4, 5):
                raise OSError("simulated file lock")
            return real(source, dest)
        with patch.object(audit, "tracked_rename", side_effect=fail_finalize_and_rollback):
            with self.assertRaisesRegex(RuntimeError, "rollback was incomplete.*new.flac.*old.flac"):
                audit.apply_redundant_album_artist_filename_group(self.root, finding)
        self.assertEqual(b"synthetic", (self.folder / "new.flac").read_bytes())
        self.assertEqual(b"synthetic lyrics", self.lyrics.read_bytes())


if __name__ == "__main__":
    unittest.main()
