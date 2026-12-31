"""Controlled tests of the shared interactive main workflow; no music writes."""
import importlib.util
import io
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_phase_main", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


def report(findings=()):
    return {"root": str(Path.cwd()), "resolved_root": str(Path.cwd()),
            "findings": list(findings), "mutagen_available": True,
            "counts": {"files": 0, "active_audio": 0, "by_severity": {},
                       "by_category": {}, "by_extension": {}},
            "check_coverage": {}, "_observed_files": {}}


def decision(applied="", skipped="", failed="", decisions=()):
    return {"applied_codes": applied, "skipped_codes": skipped,
            "failed_codes": failed, "decisions": list(decisions)}


class InteractiveMainTests(unittest.TestCase):
    def run_main(self, audits, decisions):
        class FakeAudit:
            audio_files = []
            def __init__(self, *args, **kwargs):
                pass
            def audit(self, *args, **kwargs):
                item = next(audits)
                if isinstance(item, Exception):
                    raise item
                return item
        output = io.StringIO()
        with patch.object(audit, "BatchAudit", FakeAudit), \
             patch.object(audit, "_BATCH_SESSION", None), \
             patch.object(audit, "_BATCH_FOLDER_LOCK", None), \
             patch.object(audit, "load_behavior_defaults", return_value=audit.BehaviorDefaults()), \
             patch.object(audit, "check_lyric_converter_updates_monthly"), \
             patch.object(audit, "missing_lyric_txt_converter_warning"), \
             patch.object(audit, "run_dependency_preflight", return_value=True), \
             patch.object(audit, "start_batch_session"), \
             patch.object(audit, "normalize_batch_preflight_paths", side_effect=lambda p: (p, [])), \
             patch.object(audit, "bake_replaygain_for_batch", return_value=[]), \
             patch.object(audit, "interactive_apply", side_effect=decisions), \
             patch.object(audit, "offer_post_audit_waveform_review", return_value=None), \
             patch.object(audit, "retry_failed_waveforms", return_value=None), \
             patch.object(audit, "offer_backup_cleanup"), \
             patch.object(sys, "stdout", output):
            status = audit._main([str(Path.cwd()), "--interactive", "--no-embed-lyrics",
                                  "--no-find-cover", "--no-silence-check",
                                  "--no-review-waveforms", "--no-pager", "--no-color"])
        return status, output.getvalue()

    def test_clean_fresh_scan_returns_success(self):
        status, output = self.run_main(iter([report(), report()]),
                                       [decision()])
        self.assertEqual(0, status)
        self.assertIn("AUDIT COMPLETE", output)

    def test_freshly_revealed_declined_finding_remains_unresolved(self):
        finding = {"category": "missing_album_tracks", "path": "synthetic",
                   "severity": "ask_first", "code": "A", "message": "gap"}
        status, output = self.run_main(
            iter([report(), report([finding])]),
            [decision(), decision(skipped="A", decisions=[
                {"code": "A", "finding": finding, "skipped": True, "error": None}])])
        self.assertEqual(1, status)
        self.assertIn("MORE WORK REMAINS", output)

    def test_final_scan_error_is_reported_as_failure(self):
        status, output = self.run_main(iter([report(), OSError("synthetic scan error")]),
                                       [decision()])
        self.assertEqual(1, status)
        self.assertIn("FINAL VERIFICATION FAILED", output)
        self.assertIn("Details in journal", output)


if __name__ == "__main__":
    unittest.main()
