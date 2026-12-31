"""Inconsistent track-number padding must be reported, not silently missed."""
import importlib.util
from pathlib import Path
import sys
import unittest

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_padding_consistency", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class PaddingConsistencyTests(unittest.TestCase):
    def test_mixed_padding_with_same_separator_is_reported(self):
        root = Path.cwd()
        folder = root / "Synthetic Artist" / "2020 - Synthetic Album"
        records = [(folder / name, {"album": ["Synthetic"]}) for name in
                   ("01_First.flac", "2_Second.flac", "03_Third.flac")]
        auditor = audit.BatchAudit(root)
        auditor.audit_album_consistency(folder, records)
        self.assertIn("inconsistent_track_number_padding",
                      [finding.category for finding in auditor.findings])

    def test_natural_digit_growth_is_not_inconsistent_padding(self):
        root = Path.cwd()
        folder = root / "Synthetic Artist" / "2020 - Synthetic Album"
        for names in (("01_First.flac", "02_Second.flac", "10_Tenth.flac", "100_Hundredth.flac"),
                      ("1_First.flac", "2_Second.flac", "10_Tenth.flac"),
                      ("1_01_First.flac", "1_02_Second.flac", "1_10_Tenth.flac")):
            with self.subTest(names=names):
                auditor = audit.BatchAudit(root)
                auditor.audit_album_consistency(folder, [
                    (folder / name, {"album": ["Synthetic"]}) for name in names])
                self.assertNotIn("inconsistent_track_number_padding",
                                 [finding.category for finding in auditor.findings])


if __name__ == "__main__":
    unittest.main()
