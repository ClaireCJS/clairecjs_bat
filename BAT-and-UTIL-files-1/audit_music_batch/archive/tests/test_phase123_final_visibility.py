"""Remaining findings are useful, bounded, and safe to display."""
import importlib.util
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_final_visibility", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class FinalVisibilityTests(unittest.TestCase):
    def test_many_findings_show_limit_and_omission_count(self):
        report = {"counts": {"files": 27}, "findings": [
            {"severity": "problem", "path": f"file{i}.lrc", "message": "bad timing"}
            for i in range(27)]}
        stream = io.StringIO()
        with patch.object(sys, "stdout", stream):
            result = audit.print_final_audit_verification(
                report, action_failures=0, waveform_result=None,
                waveform_handoff_failed=False, use_color=False)
        output = stream.getvalue()
        self.assertFalse(result["complete"])
        self.assertIn("file0.lrc: bad timing", output)
        self.assertIn("file24.lrc: bad timing", output)
        self.assertNotIn("file25.lrc:", output)
        self.assertIn("2 additional findings not shown", output)

    def test_multiline_message_is_flattened_and_bounded(self):
        report = {"counts": {"files": 1}, "findings": [
            {"severity": "problem", "path": "track.lrc",
             "message": "first\nsecond " + "x" * 500}]}
        stream = io.StringIO()
        with patch.object(sys, "stdout", stream):
            audit.print_final_audit_verification(
                report, action_failures=0, waveform_result=None,
                waveform_handoff_failed=False, use_color=False)
        output = stream.getvalue()
        self.assertIn("track.lrc: first second ", output)
        self.assertNotIn("x" * 300, output)
        self.assertIn("...", output)


if __name__ == "__main__":
    unittest.main()
