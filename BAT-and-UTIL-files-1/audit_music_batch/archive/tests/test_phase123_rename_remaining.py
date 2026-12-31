"""Remaining applicable grouped-rename paths; fixtures are synthetic."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_rename_remaining", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class RemainingRenameTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="audit_remaining_synthetic_"))
        self.folder = self.root / "album"
        self.folder.mkdir()

    def tearDown(self):
        print(f"Synthetic fixtures retained: {self.root}")

    def test_temporary_restore_failure_reports_location(self):
        audio = self.folder / "old.flac"
        lyrics = self.folder / "old.lrc"
        audio.write_bytes(b"synthetic audio")
        lyrics.write_bytes(b"synthetic lyrics")
        finding = {"path": "album", "details": {"renames": [
            {"before": "album/old.flac", "after": "album/new.flac"},
            {"before": "album/old.lrc", "after": "album/new.lrc"}]}}
        real = audit.tracked_rename
        calls = 0
        def fail_staging_and_restore(source, destination):
            nonlocal calls
            calls += 1
            if calls in (2, 3):
                raise OSError("simulated lock")
            return real(source, destination)
        with patch.object(audit, "tracked_rename", side_effect=fail_staging_and_restore):
            with self.assertRaisesRegex(RuntimeError, "rollback was incomplete.*tmp.*old.flac"):
                audit.apply_redundant_album_artist_filename_group(self.root, finding)
        retained = list(self.folder.glob(".audit_music_batch-rename-*.tmp"))
        self.assertEqual(1, len(retained))
        self.assertEqual(b"synthetic audio", retained[0].read_bytes())
        self.assertEqual(b"synthetic lyrics", lyrics.read_bytes())

    def test_sidecar_only_group_never_migrates_waveform_cache(self):
        lyrics = self.folder / "old.lrc"
        lyrics.write_bytes(b"synthetic lyrics")
        finding = {"path": "album", "details": {"renames": [
            {"before": "album/old.lrc", "after": "album/new.lrc"}]}}
        with patch.object(audit, "migrate_waveform_review_cache_path") as migrate:
            audit.apply_redundant_album_artist_filename_group(self.root, finding)
        migrate.assert_not_called()
        self.assertEqual(b"synthetic lyrics", (self.folder / "new.lrc").read_bytes())


if __name__ == "__main__":
    unittest.main()
