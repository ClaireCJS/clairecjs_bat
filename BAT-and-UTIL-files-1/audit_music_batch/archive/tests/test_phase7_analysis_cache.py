"""Persistent-cache and report regressions using generated non-musical fixtures."""
import contextlib
import importlib.util
import io
import json
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import Mock, patch
import wave


program = Path(os.environ.get("AUDIT_PHASE7_PROGRAM", r"C:\BAT\audit_music_batch\audit_music_batch.py"))
spec = importlib.util.spec_from_file_location("audit_phase7_under_test", program)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class AnalysisCacheTests(unittest.TestCase):
    def setUp(self):
        self.tmp = Path(tempfile.mkdtemp(prefix="audit_phase7_synthetic_"))
        self.root = self.tmp / "scope"
        self.root.mkdir()
        self.db = self.tmp / "cache" / "analysis.sqlite3"
        self.legacy = self.tmp / "legacy.sqlite3"
        self.ffmpeg = shutil.which("ffmpeg")
        for key, value in {"audit_cache_path": self.db, "legacy_deep_cache_path": self.legacy,
                           "remembered_no_database_path": self.tmp / "choices.sqlite3"}.items():
            mocked = patch.object(audit, key, return_value=value)
            mocked.start()
            self.addCleanup(mocked.stop)

    def wave(self, name, signal=False):
        path = self.tmp / name
        with wave.open(str(path), "wb") as out:
            out.setnchannels(1)
            out.setsampwidth(2)
            out.setframerate(44100)
            if signal:
                block = struct.pack("<h", 10000) * 50 + struct.pack("<h", -10000) * 50
                out.writeframes(block * 882)
            else:
                out.writeframes(bytes(176400))
        return path

    def flac(self, name, source, title="Synthetic"):
        path = self.root / name
        subprocess.run(["flac", "--silent", "-T", f"TITLE={title}", "-o", str(path), str(source)],
                       check=True, capture_output=True)
        return path

    def mp3(self, target, source):
        subprocess.run([self.ffmpeg, "-nostdin", "-v", "error", "-i", str(source),
                        "-c:a", "libmp3lame", "-b:a", "96k", str(target)],
                       check=True, capture_output=True)
        return target

    def scan(self, *, silence=True, deep=False, cache_path=None):
        scanner = audit.BatchAudit(self.root, check_silence=silence, silence_threshold_seconds=0.3)
        with contextlib.redirect_stdout(io.StringIO()):
            report = scanner.audit()
            if deep:
                report = scanner.append_deep_audio_report(report, cache_path=cache_path)
        return report

    def test_same_size_same_timestamp_audio_edit_invalidates_both(self):
        track = self.mp3(self.root / "fixture.mp3", self.wave("silent.wav"))
        replacement = self.mp3(self.tmp / "signal.mp3", self.wave("signal.wav", signal=True))
        original = track.stat()
        self.assertEqual(original.st_size, replacement.stat().st_size)
        first = self.scan(deep=True)
        self.assertEqual(1, first["check_coverage"]["deep_analyzed"])
        self.assertEqual(1, first["check_coverage"]["silence_analyzed"])
        self.assertTrue(any(f["category"] == "excessive_silence" for f in first["findings"]))
        audit.backup_before_inline_replacement(track)
        shutil.copyfile(replacement, track)
        os.utime(track, ns=(original.st_atime_ns, original.st_mtime_ns))
        self.assertEqual(original.st_mtime_ns, track.stat().st_mtime_ns)
        second = self.scan(deep=True)
        self.assertEqual(1, second["check_coverage"]["deep_analyzed"])
        self.assertEqual(1, second["check_coverage"]["silence_analyzed"])
        self.assertFalse(any(f["category"] == "excessive_silence" for f in second["findings"]))
        with patch.object(audit, "deep_audio_measure", side_effect=AssertionError("unexpected decode")), \
             patch.object(audit, "detect_silence_intervals", side_effect=AssertionError("unexpected decode")):
            third = self.scan(deep=True)
        self.assertEqual(1, third["check_coverage"]["deep_cached"])
        self.assertEqual(1, third["check_coverage"]["silence_cached"])
        for check in ("silence", "deep_audio"):
            self.assertEqual([{"path": track.name, "source": "reused", "status": "examined"}],
                             third["analysis_checks"][check]["tracks"])

    def test_flac_rename_and_tag_only_edit_reuse_both(self):
        source = self.wave("source.wav", signal=True)
        original = self.flac("original.flac", source)
        renamed = self.root / "renamed.flac"
        self.scan(deep=True)
        original.rename(renamed)
        audit.backup_before_inline_replacement(renamed)
        flac = audit.FLAC(renamed)
        flac["TITLE"] = "Unrelated tag change"
        flac.save()
        with patch.object(audit, "deep_audio_measure", side_effect=AssertionError("unexpected decode")), \
             patch.object(audit, "detect_silence_intervals", side_effect=AssertionError("unexpected decode")):
            report = self.scan(deep=True)
        self.assertEqual(1, report["check_coverage"]["deep_cached"])
        self.assertEqual(1, report["check_coverage"]["silence_cached"])

    def test_legacy_temporary_deep_cache_is_validated_and_promoted(self):
        track = self.flac("fixture.flac", self.wave("silent.wav"))
        self.scan(silence=False, deep=True, cache_path=self.legacy)
        before = self.legacy.read_bytes()
        with patch.object(audit, "deep_audio_measure", side_effect=AssertionError("unexpected decode")):
            promoted = self.scan(silence=False, deep=True)
            self.assertEqual(1, promoted["check_coverage"]["deep_legacy_cached"])
            self.assertEqual("reused_legacy", promoted["analysis_checks"]["deep_audio"]["tracks"][0]["source"])
            second = self.scan(silence=False, deep=True)
        self.assertEqual("reused", second["analysis_checks"]["deep_audio"]["tracks"][0]["source"])
        self.assertEqual(track.name, second["analysis_checks"]["deep_audio"]["tracks"][0]["path"])
        self.assertEqual(before, self.legacy.read_bytes())

    def test_obsolete_stat_only_silence_cache_is_ignored(self):
        self.flac("fixture.flac", self.wave("silence.wav"))
        self.db.parent.mkdir()
        with audit.closing_database(self.db) as conn:
            conn.execute("CREATE TABLE silence_cache (intervals TEXT)")
            conn.execute("INSERT INTO silence_cache VALUES ('[]')")
        report = self.scan()
        self.assertEqual(1, report["check_coverage"]["silence_analyzed"])
        self.assertTrue(any(f["category"] == "excessive_silence" for f in report["findings"]))

    def test_concurrent_identical_audio_shares_one_silence_analysis(self):
        source = self.wave("fixture.wav")
        self.flac("first.flac", source)
        self.flac("second.flac", source)
        with patch.object(audit, "detect_silence_intervals", return_value=[]) as decode:
            report = self.scan()
        decode.assert_called_once()
        self.assertEqual(1, report["check_coverage"]["silence_analyzed"])
        self.assertEqual(1, report["check_coverage"]["silence_cached"])

    def test_threshold_check_version_and_decoder_identity_are_part_of_key(self):
        track = self.flac("fixture.flac", self.wave("silence.wav"))
        analyze = Mock(return_value=[])
        with patch.object(audit, "detect_silence_intervals", analyze):
            for threshold, expected in ((0.3, "fresh"), (0.3, "reused"), (0.5, "fresh")):
                self.assertEqual(expected, audit.cached_silence_intervals(track, threshold, self.ffmpeg).source)
            with patch.object(audit, "SILENCE_CACHE_CHECK_VERSION", audit.SILENCE_CACHE_CHECK_VERSION + 1):
                self.assertEqual("fresh", audit.cached_silence_intervals(track, 0.3, self.ffmpeg).source)
            with patch.object(audit, "phase4_tool_identity", return_value=("New decoder", 1)):
                self.assertEqual("fresh", audit.cached_silence_intervals(track, 0.3, self.ffmpeg).source)
        self.assertEqual(4, analyze.call_count)
        self.scan(silence=False, deep=True)
        with patch.object(audit, "DEEP_AUDIO_CHECK_VERSION", audit.DEEP_AUDIO_CHECK_VERSION + 1):
            self.assertEqual(1, self.scan(silence=False, deep=True)["check_coverage"]["deep_analyzed"])

    def test_failed_decode_is_not_cached_and_cache_failure_does_not_repeat_work(self):
        track = self.flac("fixture.flac", self.wave("silence.wav"))
        decode = Mock(return_value={"decode_error": "Temporary failure"})
        with patch.object(audit, "deep_audio_measure", decode):
            for _ in range(2):
                report = self.scan(silence=False, deep=True)
                row = report["analysis_checks"]["deep_audio"]["tracks"][0]
                self.assertEqual("failed", row["status"])
                self.assertIn("unsuccessful analysis was not cached", row["cache_notes"])
        self.assertEqual(2, decode.call_count)
        load, store, compute = Mock(return_value=("{}",)), Mock(side_effect=audit.sqlite3.OperationalError()), Mock(return_value=[])
        result = audit.cached_audio_analysis(
            track, audit.deep_audio_state(track), "record", load=load, store=store,
            compute=compute, reusable=audit.silence_result_reusable, digest=audit.deep_audio_identity(track)[0],
        )
        compute.assert_called_once()
        self.assertEqual(("ignored an incomplete or invalid cache entry", "cache write failed"), result.cache_notes)

    def test_content_edit_during_decode_is_not_saved_even_with_equal_stat(self):
        track = self.flac("fixture.flac", self.wave("silence.wav"))
        different = self.tmp / "replacement.flac"
        subprocess.run(["flac", "--silent", "-o", str(different), str(self.wave("noise.wav", signal=True))],
                       check=True, capture_output=True)
        state = audit.deep_audio_state(track)
        digest = audit.deep_audio_identity(track)[0]
        store = Mock()

        def decode():
            audit.backup_before_inline_replacement(track)
            shutil.copyfile(different, track)
            return []

        with patch.object(audit, "deep_audio_state", return_value=state):
            with self.assertRaisesRegex(OSError, "Audio content changed"):
                audit.cached_audio_analysis(track, state, "record", load=None, store=store, compute=decode,
                                            reusable=audit.silence_result_reusable, digest=digest)
        store.assert_not_called()

    def test_skips_and_missing_tools_are_explained_in_reports(self):
        self.flac("fixture.flac", self.wave("silence.wav"))
        report = self.scan(silence=False)
        self.assertEqual(1, report["check_coverage"]["deep_skipped"])
        self.assertEqual(1, report["check_coverage"]["silence_skipped"])
        self.assertIn("Silence analysis was not enabled.", audit.render_markdown(report, 0))
        self.assertIn("Deep analysis was not requested.", audit.render_console_report(report, 0, False))
        self.assertEqual("skipped", json.loads(json.dumps(report))["analysis_checks"]["silence"]["status"])
        report["findings"] = []
        with patch.object(audit, "prompt_for_approval", return_value=False), contextlib.redirect_stdout(io.StringIO()):
            scan = Mock()
            audit.offer_deep_audio_after_verification(
                report, "settled", scan_deep=scan, action_failures=0, waveform_result=None,
                waveform_handoff_failed=False, use_color=False,
            )
            scan.assert_not_called()
        self.assertIn("declined", report["analysis_checks"]["deep_audio"]["reason"])
        real_which = shutil.which
        with patch.object(audit.shutil, "which", side_effect=lambda tool: None if tool == "ffmpeg" else real_which(tool)):
            absent = self.scan(deep=True)
        for check in ("deep_audio", "silence"):
            self.assertEqual("unavailable", absent["analysis_checks"][check]["status"])
            self.assertIn("FFmpeg", absent["analysis_checks"][check]["reason"])


if __name__ == "__main__":
    unittest.main()
