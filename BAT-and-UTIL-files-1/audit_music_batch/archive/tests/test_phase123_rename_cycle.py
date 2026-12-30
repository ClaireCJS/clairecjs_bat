"""Exercise real grouped-rename cycle prevention on synthetic files only."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

PROGRAM = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("installed_audit_cycle", PROGRAM)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class RenameCycleTests(unittest.TestCase):
    def test_second_rule_cannot_reverse_actual_grouped_rename(self):
        root = Path(tempfile.mkdtemp(prefix="audit_cycle_synthetic_"))
        album = root / "album"
        album.mkdir()
        original = album / "01_Original.flac"
        original.write_bytes(b"synthetic test data")
        first = {"path": "album", "details": {"renames": [
            {"before": "album/01_Original.flac", "after": "album/01_Changed.flac"}
        ]}}
        audit.apply_redundant_album_artist_filename_group(root, first)
        changed = album / "01_Changed.flac"
        self.assertTrue(changed.is_file())
        reverse = {"path": "album", "details": {"renames": [
            {"before": "album/01_Changed.flac", "after": "album/01_Original.flac"}
        ]}}
        with self.assertRaisesRegex(RuntimeError, "Conflicting rename rules"):
            audit.apply_redundant_album_artist_filename_group(root, reverse)
        self.assertEqual(b"synthetic test data", changed.read_bytes())
        self.assertFalse(original.exists())
        print(f"Synthetic fixtures retained: {root}")


if __name__ == "__main__":
    unittest.main()
