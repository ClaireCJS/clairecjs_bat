"""Synthetic rename-transaction failure must restore original filenames."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_rename_rollback", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class RollbackTests(unittest.TestCase):
    def test_failed_second_finalize_restores_both_originals(self):
        root = Path(tempfile.mkdtemp(prefix="audit_rollback_synthetic_"))
        folder = root / "album"
        folder.mkdir()
        first = folder / "01_Old.flac"
        second = folder / "01_Old.lrc"
        first.write_bytes(b"synthetic audio placeholder")
        second.write_text("synthetic lyric placeholder", encoding="utf-8")
        finding = {"path": "album", "details": {"renames": [
            {"before": "album/01_Old.flac", "after": "album/01_New.flac"},
            {"before": "album/01_Old.lrc", "after": "album/01_New.lrc"},
        ]}}
        real_rename = audit.tracked_rename
        calls = []
        def fail_fourth(source, destination):
            calls.append((source, destination))
            if len(calls) == 4:
                raise OSError("synthetic rename failure")
            return real_rename(source, destination)
        with patch.object(audit, "tracked_rename", side_effect=fail_fourth):
            with self.assertRaisesRegex(OSError, "synthetic rename failure"):
                audit.apply_redundant_album_artist_filename_group(root, finding)
        self.assertEqual(b"synthetic audio placeholder", first.read_bytes())
        self.assertEqual("synthetic lyric placeholder", second.read_text(encoding="utf-8"))
        self.assertFalse((folder / "01_New.flac").exists())
        self.assertFalse((folder / "01_New.lrc").exists())
        self.assertFalse(list(folder.glob(".audit_music_batch-rename-*.tmp")))
        print(f"Synthetic fixtures retained: {root}")


if __name__ == "__main__":
    unittest.main()
