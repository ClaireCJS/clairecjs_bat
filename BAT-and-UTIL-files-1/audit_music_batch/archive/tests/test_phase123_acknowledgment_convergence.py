"""Accepting an exception during verification must itself be verified."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_ack_convergence", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class AcknowledgmentConvergenceTests(unittest.TestCase):
    def test_new_acknowledgment_triggers_a_final_rescan(self):
        finding = {"category": "album_metadata_inconsistent", "path": "album",
                   "code": "A", "severity": "ask_first", "message": "artist differs",
                   "details": {"field": "artist", "compilation": True}}
        scans = iter([{"findings": [finding]}, {"findings": []}])
        result = {"applied_codes": "", "decisions": [
            {"code": "A", "finding": finding, "skipped": True, "error": None,
             "actions": ["permanent_album_metadata_acceptance"]}]}
        with patch("builtins.print"):
            final, _, state = audit.fresh_convergence_passes(
                {"findings": []}, {"decisions": []}, lambda: next(scans),
                lambda _: result)
        self.assertEqual([], final["findings"])
        self.assertEqual("settled", state)

    def test_run_only_acknowledgment_also_rescans(self):
        finding = {"category": "album_metadata_inconsistent", "path": "album",
                   "code": "A", "severity": "ask_first", "message": "artist differs"}
        scans = iter([{"findings": [finding]}, {"findings": []}])
        decision = {"code": "A", "finding": finding, "skipped": True, "error": None,
                    "actions": ["album_metadata_accepted_this_run"]}
        with patch("builtins.print"):
            final, _, state = audit.fresh_convergence_passes(
                {"findings": []}, {"decisions": []}, lambda: next(scans),
                lambda _: {"applied_codes": "", "decisions": [decision]})
        self.assertEqual([], final["findings"])
        self.assertEqual("settled", state)


if __name__ == "__main__":
    unittest.main()
