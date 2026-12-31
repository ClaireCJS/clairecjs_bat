"""Unchanged gap decisions remain stable despite changed display codes."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_stable_gap", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class StableGapTests(unittest.TestCase):
    def test_unchanged_declined_gap_is_not_retried(self):
        old = {"category": "missing_album_tracks", "path": "album", "code": "A",
               "details": {"disc": 1, "missing": [2, 4]}}
        fresh = {"category": "missing_album_tracks", "path": "album", "code": "B",
                 "details": {"disc": 1, "missing": [4, 2]}}
        with patch("builtins.print"):
            _, _, status = audit.fresh_convergence_passes(
                {"findings": [old]}, {"decisions": []}, lambda: {"findings": [fresh]},
                lambda _: self.fail("unchanged gap must not be retried"))
        self.assertEqual("settled", status)


if __name__ == "__main__":
    unittest.main()
