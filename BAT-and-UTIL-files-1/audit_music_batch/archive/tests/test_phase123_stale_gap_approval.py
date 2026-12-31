"""Stale album-gap approval must not rename a changed synthetic folder."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_stale_gap_approval", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class StaleGapApprovalTests(unittest.TestCase):
    def test_added_track_blocks_stale_incomplete_folder_rename(self):
        root = Path(tempfile.mkdtemp(prefix="audit_stale_gap_synthetic_"))
        folder = root / "2020 - Synthetic Album"
        folder.mkdir()
        first = folder / "01_First.flac"
        first.write_bytes(b"synthetic one")
        observed = audit.folder_file_states(folder)
        added = folder / "02_Added.flac"
        added.write_bytes(b"synthetic two")
        finding = {"category": "missing_album_tracks",
                   "path": str(folder.relative_to(root)), "code": "A",
                   "severity": "ask_first", "message": "Disc 1 has gaps: 2.",
                   "details": {"missing": [2], "disc": 1}}
        with patch.object(audit, "RememberedNoStore"):
            result = audit.interactive_apply(
                {"resolved_root": str(root), "findings": [finding],
                 "_observed_files": observed}, False, key_reader=lambda: "i")
        self.assertEqual("A", result["failed_codes"])
        self.assertTrue(folder.is_dir())
        self.assertEqual(b"synthetic two", added.read_bytes())
        print(f"Synthetic fixtures retained: {root}")


if __name__ == "__main__":
    unittest.main()
