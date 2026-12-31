"""Phase 4 end-to-end checks with synthetic PCM/no music-library writes."""
import contextlib
import importlib.util
import io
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


candidate = Path(os.environ.get("AUDIT_PHASE4_PROGRAM", r"C:\BAT\audit_music_batch\audit_music_batch.py"))
spec = importlib.util.spec_from_file_location("audit_phase4_under_test", candidate)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


def categories(report):
    return {f["category"] for f in report["findings"]}


class Phase4Tests(unittest.TestCase):
    def setUp(self):
        self.fixture = Path(tempfile.mkdtemp(prefix="audit_phase4_synthetic_"))
        self.root = self.fixture / "scope"
        self.root.mkdir()
        self.cache = self.fixture / "cache.sqlite3"
        self.ffmpeg = shutil.which("ffmpeg")
        self.flac = shutil.which("flac")
        self.addCleanup(lambda: print(f"Synthetic fixtures retained: {self.fixture}"))

    def pcm(self, name, pair, *, seconds=1, rate=8000):
        source = self.fixture / name
        samples = struct.pack("<" + "h" * len(pair), *pair)
        with wave.open(str(source), "wb") as wav:
            wav.setnchannels(len(pair))
            wav.setsampwidth(2)
            wav.setframerate(rate)
            wav.writeframes(samples * int(seconds * rate))
        return source

    def encode(self, source, target, *, tags=()):
        self.assertIsNotNone(self.flac, "Synthetic fixture generation requires flac")
        subprocess.run([self.flac, "--silent", "-o", str(target),
                        *(f"--tag={tag}" for tag in tags), str(source)],
                       check=True, capture_output=True)

    def run_scan(self, *, deep=False):
        scanner = audit.BatchAudit(self.root)
        with contextlib.redirect_stdout(io.StringIO()):
            report = scanner.audit()
            if deep:
                report = scanner.append_deep_audio_report(report, cache_path=self.cache)
        return report

    def test_normal_signature_and_album_outlier_without_decode(self):
        folder = self.root / "Artist" / "2020 - Synthetic Album"
        folder.mkdir(parents=True)
        a = self.pcm("long.wav", (100, -100), seconds=30)
        b = self.pcm("short.wav", (100,), rate=16000)
        for name, source in (("01_First", a), ("02_Second", a), ("03_Possibly Truncated", b),
                             ("04_Interlude", b)):
            # The interlude uses the majority sample format for an unambiguous outlier.
            interlude = self.pcm("interlude.wav", (100, -100)) if name == "04_Interlude" else None
            self.encode(interlude or source, folder / (name + ".flac"), tags=("ALBUM=Synthetic Album",))
        (self.root / "wrong.flac").write_bytes(b"RIFF\xff\xff\xff\xffWAVE")
        with patch.object(audit, "deep_audio_decode", side_effect=AssertionError("decoded during normal scan")):
            report = self.run_scan()
        self.assertFalse(report["deep_audio"])
        self.assertEqual(5, report["check_coverage"]["deep_skipped"])
        self.assertIn("audio_signature_invalid", categories(report))
        outliers = [f for f in report["findings"] if f["category"] == "album_sample_format_outlier"]
        self.assertEqual({"channels", "sample_rate"}, {f["details"]["field"] for f in outliers})
        short = [f for f in report["findings"] if f["category"] == "unusually_short_album_track"]
        self.assertEqual(1, len(short))
        self.assertIn("03_Possibly Truncated", short[0]["path"])
        self.assertTrue(audit.phase4_short_track_exempt(Path("01_Tiny.flac"), {"artist": ["S.O.D."]}))
        self.assertTrue(audit.phase4_short_track_exempt(Path("01_Effect.flac"), {"genre": ["Sound effects"]}))

    def test_real_deep_cache_and_content_invalidation(self):
        path = self.root / "synthetic.flac"
        source = self.pcm("healthy.wav", (100, -200))
        self.encode(source, path, tags=("TITLE=original",))
        before = path.read_bytes()
        self.assertIsNotNone(self.ffmpeg)
        first = self.run_scan(deep=True)
        self.assertEqual(1, first["check_coverage"]["deep_analyzed"])
        self.assertEqual(1, first["check_coverage"]["deep_md5_verified"])
        self.assertFalse(any(c.startswith("deep_audio_") for c in categories(first)))
        self.assertEqual(before, path.read_bytes())
        variant = self.root / "renamed.flac"
        self.encode(source, variant, tags=("TITLE=changed only",))
        with patch.object(audit, "deep_audio_measure", side_effect=AssertionError("cache miss")):
            second = self.run_scan(deep=True)
        self.assertEqual(2, second["check_coverage"]["deep_cached"])
        replacement = self.fixture / "replacement.flac"
        self.encode(self.pcm("clipping.wav", (32767, 0)), replacement)
        audit.backup_before_inline_replacement(path)
        shutil.copyfile(replacement, path)
        third = self.run_scan(deep=True)
        self.assertEqual(1, third["check_coverage"]["deep_analyzed"])
        self.assertEqual(1, third["check_coverage"]["deep_cached"])
        self.assertTrue({"deep_audio_silent_channels", "deep_audio_sustained_clipping"} <= categories(third))

    def test_decode_truncation_bad_md5_no_md5_and_identical_channels(self):
        path = self.root / "dual_mono.flac"
        self.encode(self.pcm("dual.wav", (100, 100), seconds=2), path)
        content = path.read_bytes()
        self.assertEqual(b"fLaC", content[:4])
        (self.root / "bad_md5.flac").write_bytes(content[:26] + bytes([content[26] ^ 1]) + content[27:])
        (self.root / "unset_md5.flac").write_bytes(content[:26] + bytes(16) + content[42:])
        (self.root / "truncated.flac").write_bytes(content[:-15])
        report = self.run_scan(deep=True)
        self.assertTrue({"deep_audio_identical_channels", "deep_audio_flac_error",
                         "deep_audio_decode_error", "deep_flac_md5_absent"} <= categories(report))
        self.assertEqual(2, report["check_coverage"]["deep_failed"])
        self.assertEqual(1, report["check_coverage"]["deep_md5_verified"])

    def test_mp3_declared_length_detects_missing_audio(self):
        path = self.root / "full.mp3"
        subprocess.run([self.ffmpeg, "-v", "error", "-i",
                        str(self.pcm("mp3.wav", (100, -100), seconds=3, rate=44100)),
                        "-codec:a", "libmp3lame", str(path)], check=True, capture_output=True)
        content = path.read_bytes()
        self.assertIsNotNone(audit.mp3_declared_audio_bytes(path))
        (self.root / "truncated.mp3").write_bytes(content[:len(content) // 2])
        report = self.run_scan(deep=True)
        failures = [f for f in report["findings"] if f["category"] == "deep_audio_decode_error"]
        self.assertEqual(1, len(failures))
        self.assertIn("truncated.mp3", failures[0]["path"])

    def test_missing_tools_are_not_reported_as_passed(self):
        self.encode(self.pcm("mono.wav", (100,)), self.root / "synthetic.flac")
        real_which = shutil.which
        with patch.object(audit.shutil, "which", side_effect=lambda tool:
                          None if tool in {"ffmpeg", "flac"} else real_which(tool)):
            report = self.run_scan(deep=True)
        self.assertIn("deep_audio_tool_missing", categories(report))
        self.assertEqual(1, report["check_coverage"]["deep_unexamined"])
        with patch.object(audit.shutil, "which", side_effect=lambda tool:
                          None if tool == "flac" else real_which(tool)):
            report = self.run_scan(deep=True)
        self.assertIn("deep_flac_tool_missing", categories(report))
        self.assertEqual(1, report["check_coverage"]["deep_unexamined"])

    def test_changed_file_during_analysis_does_not_poison_cache(self):
        path = self.root / "synthetic.flac"
        self.encode(self.pcm("mono.wav", (100,)), path)
        state = audit.deep_audio_state(path)
        with patch.object(audit, "deep_audio_state", side_effect=[state, (*state[:-1], -1)]):
            report = self.run_scan(deep=True)
        self.assertIn("deep_audio_unexamined", categories(report))
        self.assertEqual(1, self.run_scan(deep=True)["check_coverage"]["deep_analyzed"])
        self.assertEqual(1, self.run_scan(deep=True)["check_coverage"]["deep_cached"])

    def test_multichannel_pair_and_sustained_clipping_across_chunks(self):
        normal = struct.pack("<iii", 90000, 90000, -80000)
        clipped = struct.pack("<iii", 90000, 90000, 2147483647)
        source = io.BytesIO(normal * (16384 - 25) + clipped * 50 + normal * 2)
        result = audit.deep_pcm_analysis(source, 3, 8000)
        self.assertEqual([[1, 2]], result["identical_channels"])
        self.assertEqual([3], result["clipped_channels"])
        self.assertEqual([], result["silent_channels"])

    def test_optional_prompt_gates_and_replaces_final_report(self):
        clean = {"counts": {"active_audio": 1}, "findings": [], "deep_audio": False}
        dirty = dict(clean, findings=[{"severity": "problem"}])
        defaults = dict(action_failures=0, waveform_result=None, waveform_handoff_failed=False,
                        use_color=False)
        callback = Mock(return_value=dict(dirty, deep_audio=True))
        with contextlib.redirect_stdout(io.StringIO()), patch.object(audit, "prompt_for_approval") as prompt:
            for report, convergence, override in (
                (clean, "limit", {}), (dirty, "settled", {}),
                (dict(clean, deep_audio=True), "settled", {}),
                (dict(clean, counts={"active_audio": 0}), "settled", {}),
                (clean, "settled", {"action_failures": 1}),
                (clean, "settled", {"waveform_result": {"problems": ["waveform"]}}),
            ):
                self.assertIs(report, audit.offer_deep_audio_after_verification(
                    report, convergence, scan_deep=callback, **(defaults | override)))
            prompt.assert_not_called()
            prompt.return_value = False
            self.assertIs(clean, audit.offer_deep_audio_after_verification(
                clean, "settled", scan_deep=callback, **defaults))
            callback.assert_not_called()
            prompt.return_value = True
            self.assertIs(callback.return_value, audit.offer_deep_audio_after_verification(
                clean, "settled", scan_deep=callback, **defaults))
            callback.assert_called_once_with(clean)
        self.assertTrue(audit.parse_args([".", "--deep", "--no-interactive"]).deep)

    def test_interactive_run_uses_optional_deep_result_as_final_status(self):
        self.encode(self.pcm("silent_right.wav", (100, 0)), self.root / "synthetic.flac")
        clean = self.run_scan()
        # Isolate phase 4 from unrelated missing metadata/cover findings in the
        # synthetic track. Deep analysis still uses the real scan and decoder.
        real_scan = audit.BatchAudit.audit
        real_append = audit.BatchAudit.append_deep_audio_report

        def scan(scanner, *args, **kwargs):
            report = real_scan(scanner, *args, **kwargs)
            report["findings"] = []
            report["counts"]["by_severity"] = {}
            report["counts"]["by_category"] = {}
            return report

        def append(scanner, report):
            return real_append(scanner, report, cache_path=self.cache)

        args = [str(self.root), "--interactive", "--no-embed-lyrics", "--no-find-cover",
                "--no-silence-check", "--no-review-waveforms", "--no-pager", "--no-color"]
        self.assertEqual(1, clean["counts"]["active_audio"])
        with contextlib.ExitStack() as stack:
            for name, value in {
                "run_dependency_preflight": True,
                "start_batch_session": None,
                "check_lyric_converter_updates_monthly": None,
                "missing_lyric_txt_converter_warning": None,
                "normalize_batch_preflight_paths": (self.root, []),
                "bake_replaygain_for_batch": [],
                "interactive_apply": {"decisions": [], "applied_codes": "", "failed_codes": "", "skipped_codes": ""},
                "offer_backup_cleanup": None,
                "offer_post_audit_waveform_review": None,
                "retry_failed_waveforms": None,
            }.items():
                stack.enter_context(patch.object(audit, name, return_value=value))
            stack.enter_context(patch.object(audit, "load_behavior_defaults", return_value=audit.BehaviorDefaults()))
            stack.enter_context(patch.object(audit.BatchAudit, "audit", scan))
            stack.enter_context(patch.object(audit.BatchAudit, "append_deep_audio_report", append))
            prompt = stack.enter_context(patch.object(audit, "prompt_for_approval", return_value=True))
            output = stack.enter_context(contextlib.redirect_stdout(io.StringIO()))
            self.assertEqual(1, audit._main(args))
            prompt.assert_called_once()
            self.assertIn("silent channels", output.getvalue().lower())
            self.assertIn("MORE WORK REMAINS", output.getvalue())
            prompt.reset_mock()
            self.assertEqual(1, audit._main([*args, "--deep"]))
            prompt.assert_not_called()
            self.assertIn("1 cached", output.getvalue())


if __name__ == "__main__":
    unittest.main()
