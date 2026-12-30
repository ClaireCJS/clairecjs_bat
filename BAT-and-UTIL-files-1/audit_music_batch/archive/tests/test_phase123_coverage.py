"""Regression tests against the installed audit program; no music writes."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

PROGRAM = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_coverage_installed", PROGRAM)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class ConvergenceCoverage(unittest.TestCase):
    def test_no_findings_settles_without_applying(self):
        with patch.object(audit, "console_safe_text", side_effect=lambda _: "status"):
            with patch("builtins.print"):
                scan, result, status = audit.fresh_convergence_passes(
                    {"findings": []}, {"decisions": []}, lambda: {"findings": []},
                    lambda _: self.fail("Unexpected action"))
        self.assertEqual("settled", status)
        self.assertEqual([], scan["findings"])
        self.assertEqual("", result["failed_codes"])

    def test_previously_failed_finding_is_not_retried(self):
        finding = {"category": "x", "path": "same", "code": "A"}
        with patch("builtins.print"):
            _, result, status = audit.fresh_convergence_passes(
                {"findings": [finding]},
                {"decisions": [{"code": "A", "error": "failed", "finding": finding}]},
                lambda: {"findings": [finding]},
                lambda _: self.fail("Failed action was retried"))
        self.assertEqual("settled", status)
        self.assertEqual("A", result["failed_codes"])

    def test_invalid_pass_limit_is_rejected(self):
        with self.assertRaises(ValueError):
            audit.fresh_convergence_passes({}, {}, lambda: {}, lambda _: {}, max_passes=0)


class AlbumCoverage(unittest.TestCase):
    def setUp(self):
        self.root = Path.cwd()

    def run_album(self, folder, names):
        auditor = audit.BatchAudit(self.root)
        records = [(folder / name, {"album": ["Same"]}) for name in names]
        auditor.audit_album_consistency(folder, records)
        return auditor

    def test_deliberate_subtracks_not_duplicate(self):
        folder = self.root / "Artist" / "2020 - Album"
        aud = self.run_album(folder, ["07_1_First.flac", "07_2_Second.flac"])
        self.assertNotIn("duplicate_track_number", [f.category for f in aud.findings])

    def test_repeated_subtrack_is_duplicate(self):
        folder = self.root / "Artist" / "2020 - Album"
        aud = self.run_album(folder, ["07_1_First.flac", "07_1_Second.flac"])
        self.assertIn("duplicate_track_number", [f.category for f in aud.findings])

    def test_joined_track_is_not_missing(self):
        folder = self.root / "Artist" / "2020 - Album"
        aud = self.run_album(folder, ["01_One -- 02_Two.flac", "03_Three.flac"])
        self.assertNotIn("missing_album_tracks", [f.category for f in aud.findings])

    def test_explicit_partial_does_not_offer_incomplete(self):
        folder = self.root / "Artist" / "2020 - Album [partial]"
        aud = self.run_album(folder, ["01_One.flac", "03_Three.flac"])
        self.assertNotIn("missing_album_tracks", [f.category for f in aud.findings])

    def test_compilation_ancestor_recognized_without_year_in_folder(self):
        folder = self.root / "COMPILATIONS" / "Unnumbered Release Name"
        aud = self.run_album(folder, ["01_One.flac", "03_Three.flac"])
        self.assertIn("missing_album_tracks", [f.category for f in aud.findings])

    def test_compilation_with_different_albums_does_not_offer_incomplete(self):
        folder = self.root / "COMPILATIONS" / "Various"
        aud = audit.BatchAudit(self.root)
        with patch.object(audit, "RememberedNoStore") as store:
            store.return_value.folder_choice.return_value = None
            aud.audit_album_consistency(folder, [
                (folder / "01_One.flac", {"album": ["Album One"]}),
                (folder / "03_Three.flac", {"album": ["Album Two"]}),
            ])
        self.assertNotIn("missing_album_tracks", [f.category for f in aud.findings])

    def test_compilation_prefix_and_suffix_are_reviewable(self):
        for name in ("C - Collection", "Collection [comp]", "Collection [compilation]"):
            with self.subTest(name=name):
                folder = self.root / "Artist" / name
                aud = self.run_album(folder, ["01_One.flac", "03_Three.flac"])
                self.assertIn("missing_album_tracks", [f.category for f in aud.findings])


class LyricCoverage(unittest.TestCase):
    def test_final_lrc_tolerance_only_applies_to_last_timestamp(self):
        fn = audit.inspect_lyric_sidecar
        self.assertEqual([], fn("[00:01]a\n[00:11.9]b", ".lrc", 10))
        self.assertIn("LRC timestamp exceeds audio duration",
                      fn("[00:10.1]a\n[00:11]b", ".lrc", 10))
        self.assertIn("LRC timestamp exceeds audio duration",
                      fn("[00:12.1]a", ".lrc", 10))

    def test_srt_bad_duration_overlap_and_outside_audio(self):
        text = ("1\n00:00:01,000 --> 00:00:02,000\nx\n\n"
                "2\n00:00:01,500 --> 00:00:03,000\ny")
        issues = audit.inspect_lyric_sidecar(text, ".srt", 2)
        self.assertIn("SRT cues substantially overlap", issues)
        self.assertIn("SRT cue exceeds audio duration", issues)
        self.assertIn("negative or zero-duration SRT cue",
                      audit.inspect_lyric_sidecar("1\n00:00:00,500 --> 00:00:00,500\nx", ".srt", 2))

    def test_unmarked_orphan_txt_is_ambiguous(self):
        folder = Path.cwd()
        self.assertEqual("possible_txt", audit.orphan_lyric_sidecar_kind(folder / "random.txt", set(), set()))
        self.assertIsNone(audit.orphan_lyric_sidecar_kind(folder / "random.txt", {(folder, "random")}, set()))


if __name__ == "__main__":
    unittest.main()
