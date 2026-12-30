"""Additional phase 1–3 branch tests against the installed auditor."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_branches", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class ConvergenceBranches(unittest.TestCase):
    def test_limit_and_no_changes(self):
        report = {"findings": [{"category": "x", "path": "p", "code": "A"}]}
        with patch("builtins.print"):
            _, _, status = audit.fresh_convergence_passes(
                {"findings": []}, {"decisions": []}, lambda: report,
                lambda _: self.fail("must not apply on final scan"), max_passes=1)
            self.assertEqual("limit", status)
            _, _, status = audit.fresh_convergence_passes(
                {"findings": []}, {"decisions": []}, lambda: report,
                lambda _: {"applied_codes": "", "decisions": []})
            self.assertEqual("no_changes", status)

    def test_identical_rename_is_not_cycle(self):
        self.assertFalse(audit.rename_rule_would_cycle(Path("a"), Path("a"), []))


class AlbumBranches(unittest.TestCase):
    def setUp(self):
        self.root = Path.cwd()
        self.folder = self.root / "Artist" / "2020 - Album"
        self.auditor = audit.BatchAudit(self.root)

    def check(self, pairs, folder=None):
        folder = folder or self.folder
        self.auditor.audit_album_consistency(folder, [(folder / name, tags) for name, tags in pairs])
        return [f.category for f in self.auditor.findings]

    def test_not_album_and_unparseable_numbering(self):
        self.check([("one.flac", {}), ("two.flac", {})], self.root / "loose")
        self.assertEqual(1, self.auditor.check_coverage["album_numbering_not_applicable"])
        self.check([("01_One.flac", {}), ("two.flac", {})])
        self.assertEqual(1, self.auditor.check_coverage["album_numbering_unexamined"])

    def test_zero_number_is_not_examined(self):
        self.check([("00_Zero.flac", {}), ("01_One.flac", {})])
        self.assertEqual(1, self.auditor.check_coverage["album_numbering_unexamined"])

    def test_tagged_discs_with_gap_and_invalid_tag(self):
        cats = self.check([("01_One.flac", {"discnumber": ["1"]}),
                           ("01_Three.flac", {"discnumber": ["3"]}),
                           ("02_Invalid.flac", {"discnumber": ["bad"], "tracknumber": ["bad"]})])
        self.assertIn("missing_album_discs", cats)

    def test_mismatch_and_mixed_separators(self):
        cats = self.check([("01_One.flac", {"tracknumber": ["2"]}),
                           ("02 - Two.flac", {"tracknumber": ["2"]})])
        self.assertIn("album_number_mismatch", cats)
        self.assertIn("inconsistent_track_separators", cats)


class LyricBranches(unittest.TestCase):
    def test_bad_lrc_and_backwards_times(self):
        issues = audit.inspect_lyric_sidecar("[00:04]a\n[00:03]b\n[00:65]c", ".lrc", 10)
        self.assertIn("invalid LRC timestamp", issues)
        self.assertIn("LRC timestamps go backwards", issues)

    def test_invalid_malformed_and_backwards_srt(self):
        text = ("1\n00:00:03,000 --> 00:00:04,000\nx\n\n"
                "2\n00:00:01,000 --> 00:00:02,000\ny\n\n"
                "3\n00:65:00,000 --> 00:66:00,000\nz\n\n4\nbad --> timing\nx")
        issues = audit.inspect_lyric_sidecar(text, ".srt", 10)
        for item in ("SRT cues go backwards", "invalid SRT timestamp", "malformed SRT timing line"):
            self.assertIn(item, issues)

    def test_encoding_advertisement_and_repetition(self):
        text = "Iâ€™m here\nSubtitles by Website\n" + "long repeated sentence\n" * 4
        issues = audit.inspect_lyric_sidecar(text, ".txt", None)
        for item in ("possible character-encoding damage", "possible transcription-service advertisement",
                     "same lyric line repeated at least four consecutive times"):
            self.assertIn(item, issues)


if __name__ == "__main__":
    unittest.main()
