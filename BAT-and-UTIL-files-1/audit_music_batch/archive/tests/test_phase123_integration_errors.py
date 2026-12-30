"""Phase 1–3 integration error paths without changing real music files."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_integration_errors", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class LyricIntegrationErrors(unittest.TestCase):
    def setUp(self):
        self.root = Path.cwd()
        self.audio = self.root / "synthetic" / "track.flac"
        self.sidecar = self.audio.with_suffix(".lrc")
        self.auditor = audit.BatchAudit(self.root)
        self.auditor.audio_files = [self.audio]
        self.snapshot = {"duration": None, "channels": 2, "title": ["T"],
                         "artist": ["A"], "album": ["B"], "genre": ["Rock"],
                         "art_count": 1, "comments": [], "urls": [],
                         "lyrics": {}, "replaygain": {}}

    def perform(self, reader):
        with patch.object(self.auditor, "tag_snapshot", return_value=self.snapshot), \
             patch.object(self.auditor, "sidecar", side_effect=lambda p, ext: self.sidecar if ext == ".lrc" else None), \
             patch.object(audit, "read_text", side_effect=reader), \
             patch.object(audit, "corrupted_legacy_id3_frames", return_value={}), \
             patch.object(audit, "find_lyric_sidecar", return_value=None), \
             patch.object(audit, "embeddable_front_art_candidates", return_value=[]), \
             patch.object(self.auditor, "artwork_sidecars_for_audio", return_value=[]):
            self.auditor.audit_audio_tags()

    def test_missing_mutagen_counts_unexamined(self):
        with patch.object(audit, "mutagen_file", None):
            self.auditor.audit_audio_tags()
        self.assertEqual(1, self.auditor.check_coverage["audio_unexamined"])
        self.assertIn("dependency_missing", [f.category for f in self.auditor.findings])

    def test_unreadable_audio_counts_failure(self):
        with patch.object(self.auditor, "tag_snapshot", return_value={"error": "synthetic"}):
            self.auditor.audit_audio_tags()
        self.assertEqual(1, self.auditor.check_coverage["audio_failed"])
        self.assertIn("unreadable_audio", [f.category for f in self.auditor.findings])

    def test_lyric_read_failure_is_recorded_without_rewrite(self):
        self.perform(OSError("synthetic read failure"))
        self.assertEqual(1, self.auditor.check_coverage["lyric_failed"])
        self.assertIn("lyric_sidecar_read_error", [f.category for f in self.auditor.findings])

    def test_unknown_duration_counts_unexamined_timing(self):
        self.perform(lambda _: "[00:01]synthetic line")
        self.assertEqual(1, self.auditor.check_coverage["lyric_no_issues"])
        self.assertEqual(1, self.auditor.check_coverage["lyric_duration_unexamined"])


if __name__ == "__main__":
    unittest.main()
