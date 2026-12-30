"""Synthetic grouped-rename safety tests; no existing music is touched."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_rename_safety", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class GroupedRenameSafety(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="audit_safety_synthetic_"))
        self.album = self.root / "album"
        self.album.mkdir()
        self.audio = self.album / "01_Old.flac"
        self.audio.write_bytes(b"synthetic audio")

    def tearDown(self):
        print(f"Synthetic fixtures retained: {self.root}")

    def finding(self, mappings):
        return {"path": "album", "details": {"renames": [
            {"before": before, "after": after} for before, after in mappings]}}

    def test_destination_collision_preserves_both(self):
        dest = self.album / "01_New.flac"
        dest.write_bytes(b"already present")
        with self.assertRaises(FileExistsError):
            audit.apply_redundant_album_artist_filename_group(self.root, self.finding([
                ("album/01_Old.flac", "album/01_New.flac")]))
        self.assertEqual(b"synthetic audio", self.audio.read_bytes())
        self.assertEqual(b"already present", dest.read_bytes())

    def test_duplicate_destinations_abort_before_renaming(self):
        second = self.album / "02_Old.flac"
        second.write_bytes(b"second")
        with self.assertRaises(FileExistsError):
            audit.apply_redundant_album_artist_filename_group(self.root, self.finding([
                ("album/01_Old.flac", "album/01_New.flac"),
                ("album/02_Old.flac", "album/01_New.flac")]))
        self.assertTrue(self.audio.exists())
        self.assertTrue(second.exists())

    def test_missing_sources_are_reported_unchanged(self):
        actions = audit.apply_redundant_album_artist_filename_group(self.root, self.finding([
            ("album/missing.flac", "album/new.flac")]))
        self.assertIn("unchanged:grouped_rename_sources_refreshed", actions)
        self.assertTrue(self.audio.exists())

    def test_outside_destination_is_rejected(self):
        with self.assertRaises(ValueError):
            audit.apply_redundant_album_artist_filename_group(self.root, self.finding([
                ("album/01_Old.flac", "../outside.flac")]))
        self.assertTrue(self.audio.exists())

    def test_missing_album_is_rejected(self):
        with self.assertRaises(NotADirectoryError):
            audit.apply_redundant_album_artist_filename_group(
                self.root, {"path": "missing", "details": {"renames": []}})
        self.assertTrue(self.audio.exists())


if __name__ == "__main__":
    unittest.main()
