"""Final audit-status tests against the installed auditor."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_phase123_final", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class FinalStatusTests(unittest.TestCase):
    def status(self, findings=(), failures=0, waveform=None, handoff=False):
        report = {"findings": list(findings), "counts": {"files": 5}}
        with patch("builtins.print"):
            return audit.print_final_audit_verification(
                report, action_failures=failures, waveform_result=waveform,
                waveform_handoff_failed=handoff, use_color=False)

    def test_clean_audit_is_complete(self):
        result = self.status([{"severity": "info"}])
        self.assertTrue(result["complete"])
        self.assertEqual(5, result["files_examined"])

    def test_findings_prevent_clean_status(self):
        for severity in ("problem", "safe_fix", "safe_cleanup", "ask_first"):
            with self.subTest(severity=severity):
                result = self.status([{"severity": severity}])
                self.assertFalse(result["complete"])
                self.assertEqual(1, result["severity_counts"][severity])

    def test_failed_actions_or_waveforms_prevent_clean_status(self):
        self.assertFalse(self.status(failures=1)["complete"])
        self.assertFalse(self.status(waveform={"failed": ["x"]})["complete"])
        self.assertFalse(self.status(waveform={"problems": ["x"]})["complete"])
        self.assertFalse(self.status(handoff=True)["complete"])

    def test_waveform_handoff_failure_is_not_double_counted(self):
        result = self.status(waveform={"failed": ["x"]}, handoff=True)
        self.assertEqual(1, result["failures"])


if __name__ == "__main__":
    unittest.main()
