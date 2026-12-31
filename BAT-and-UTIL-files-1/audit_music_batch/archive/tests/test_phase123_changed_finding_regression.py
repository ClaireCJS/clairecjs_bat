"""A materially changed finding must not be lost across verification scans."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_changed_finding", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class ChangedFindingTests(unittest.TestCase):
    def test_changed_track_gap_at_same_folder_is_reviewed(self):
        old = {"category": "missing_album_tracks", "path": "album",
               "severity": "ask_first", "code": "A", "message": "Disc 1 has gaps: 2.",
               "details": {"missing": [2], "disc": 1}}
        new = {"category": "missing_album_tracks", "path": "album",
               "severity": "ask_first", "code": "B", "message": "Disc 1 has gaps: 4.",
               "details": {"missing": [4], "disc": 1}}
        calls = []
        def apply(report):
            calls.extend(report["findings"])
            return {"applied_codes": "", "decisions": []}
        with patch("builtins.print"):
            audit.fresh_convergence_passes({"findings": [old]}, {"decisions": []},
                                           lambda: {"findings": [new]}, apply)
        self.assertEqual([new], calls)


if __name__ == "__main__":
    unittest.main()
