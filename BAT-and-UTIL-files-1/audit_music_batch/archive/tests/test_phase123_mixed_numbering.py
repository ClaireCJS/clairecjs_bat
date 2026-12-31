"""A mixed numbered album must not silently skip the unnumbered track."""
import importlib.util
from pathlib import Path
import sys
import unittest

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_mixed_numbering", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class MixedNumberingTests(unittest.TestCase):
    def test_mixed_numbered_and_unnumbered_album_is_reported(self):
        root = Path.cwd()
        folder = root / "Synthetic Artist" / "2020 - Synthetic Album"
        records = [(folder / name, {"album": ["Synthetic"]}) for name in
                   ("01_First.flac", "02_Second.flac", "Third.flac")]
        auditor = audit.BatchAudit(root)
        auditor.audit_album_consistency(folder, records)
        categories = [f.category for f in auditor.findings]
        self.assertIn("album_numbering_unrecognized", categories)
        self.assertNotIn("missing_album_tracks", categories)

    def test_multiple_unnumbered_tracks_and_metadata_are_reported(self):
        root = Path.cwd()
        folder = root / "Synthetic Artist" / "2020 - Synthetic Album"
        records = [
            (folder / "01_First.flac", {"album": ["Synthetic"]}),
            (folder / "Second.flac", {"album": ["Different"]}),
            (folder / "Third.flac", {"album": ["Synthetic"]}),
        ]
        auditor = audit.BatchAudit(root)
        auditor.audit_album_consistency(folder, records)
        categories = [f.category for f in auditor.findings]
        self.assertEqual(2, categories.count("album_numbering_unrecognized"))
        self.assertIn("album_metadata_inconsistent", categories)
        self.assertNotIn("missing_album_tracks", categories)

    def test_fully_unnumbered_folder_does_not_guess_track_gaps(self):
        root = Path.cwd()
        folder = root / "Synthetic Artist" / "2020 - Synthetic Album"
        auditor = audit.BatchAudit(root)
        auditor.audit_album_consistency(folder, [
            (folder / "First.flac", {"album": ["Synthetic"]}),
            (folder / "Second.flac", {"album": ["Synthetic"]}),
        ])
        self.assertNotIn("album_numbering_unrecognized", [f.category for f in auditor.findings])
        self.assertNotIn("missing_album_tracks", [f.category for f in auditor.findings])


if __name__ == "__main__":
    unittest.main()
