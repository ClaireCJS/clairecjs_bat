"""Test rollback collision guards without touching any music library."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_rollback_guards", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class RollbackGuardTests(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix="audit_guard_synthetic_"))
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

    def test_finalized_rollback_does_not_overwrite_reappeared_source(self):
        original_rename = audit.tracked_rename
        original_exists = Path.exists
        state = {"calls": 0, "rollback": False}
        def rename(source, dest):
            state["calls"] += 1
            if state["calls"] == 4:
                state["rollback"] = True
                raise OSError("synthetic finalization failure")
            return original_rename(source, dest)
        def exists(path):
            if state["rollback"] and path == self.audio:
                return True  # Simulate another process recreating the name.
            return original_exists(path)
        with patch.object(audit, "tracked_rename", side_effect=rename), \
             patch.object(Path, "exists", exists):
            with self.assertRaisesRegex(RuntimeError, r"rollback was incomplete.*new.flac.*old.flac"):
                audit.apply_redundant_album_artist_filename_group(self.root, self.finding)
        self.assertEqual(b"synthetic audio", (self.folder / "new.flac").read_bytes())
        self.assertEqual(b"synthetic lyrics", self.lyrics.read_bytes())

    def test_temporary_rollback_does_not_overwrite_reappeared_source(self):
        original_rename = audit.tracked_rename
        original_exists = Path.exists
        state = {"calls": 0, "rollback": False}
        def rename(source, dest):
            state["calls"] += 1
            if state["calls"] == 2:
                state["rollback"] = True
                raise OSError("synthetic staging failure")
            return original_rename(source, dest)
        def exists(path):
            if state["rollback"] and path == self.audio:
                return True
            return original_exists(path)
        with patch.object(audit, "tracked_rename", side_effect=rename), \
             patch.object(Path, "exists", exists):
            with self.assertRaisesRegex(RuntimeError, r"rollback was incomplete.*tmp.*old.flac"):
                audit.apply_redundant_album_artist_filename_group(self.root, self.finding)
        retained = list(self.folder.glob(".audit_music_batch-rename-*.tmp"))
        self.assertEqual(1, len(retained))
        self.assertEqual(b"synthetic audio", retained[0].read_bytes())

    def test_missing_finalized_and_original_are_reported(self):
        original_rename = audit.tracked_rename
        original_exists = Path.exists
        state = {"calls": 0, "rollback": False}
        def rename(source, dest):
            state["calls"] += 1
            if state["calls"] == 4:
                state["rollback"] = True
                raise OSError("synthetic finalization failure")
            return original_rename(source, dest)
        def exists(path):
            if state["rollback"] and path in (self.audio, self.folder / "new.flac"):
                return False
            return original_exists(path)
        with patch.object(audit, "tracked_rename", side_effect=rename), \
             patch.object(Path, "exists", exists):
            with self.assertRaisesRegex(RuntimeError, "Neither .*new.flac.*old.flac"):
                audit.apply_redundant_album_artist_filename_group(self.root, self.finding)
        self.assertEqual(b"synthetic audio", (self.folder / "new.flac").read_bytes())

    def test_missing_temporary_and_original_are_reported(self):
        original_rename = audit.tracked_rename
        original_exists = Path.exists
        state = {"calls": 0, "rollback": False}
        def rename(source, dest):
            state["calls"] += 1
            if state["calls"] == 2:
                state["rollback"] = True
                raise OSError("synthetic staging failure")
            return original_rename(source, dest)
        def exists(path):
            if state["rollback"] and (path == self.audio or path.name.startswith(".audit_music_batch-rename-")):
                return False
            return original_exists(path)
        with patch.object(audit, "tracked_rename", side_effect=rename), \
             patch.object(Path, "exists", exists):
            with self.assertRaisesRegex(RuntimeError, "Neither .*tmp.*old.flac"):
                audit.apply_redundant_album_artist_filename_group(self.root, self.finding)
        self.assertEqual(b"synthetic audio", next(self.folder.glob(".audit_music_batch-rename-*.tmp")).read_bytes())


if __name__ == "__main__":
    unittest.main()
