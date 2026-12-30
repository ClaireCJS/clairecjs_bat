"""Exercise remaining reachable phase 1–3 branches on the installed auditor."""
import importlib.util
from pathlib import Path
import sys
import unittest

path = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_remaining_branches", path)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class RemainingReachableBranches(unittest.TestCase):
    def test_rename_graph_revisits_node_without_cycle(self):
        p = Path.cwd()
        history = [(p/"b", p/"c"), (p/"b", p/"d"),
                   (p/"c", p/"e"), (p/"d", p/"e")]
        self.assertFalse(audit.rename_rule_would_cycle(p/"a", p/"b", history))

    def test_explicit_disc_prefix_takes_precedence_over_tag_for_comparison(self):
        root = Path.cwd()
        folder = root / "Artist" / "2020 - Album"
        check = audit.BatchAudit(root)
        check.audit_album_consistency(folder, [
            (folder / "1_01_One.flac", {"discnumber": ["1"], "album": ["Album"]}),
            (folder / "1_02_Two.flac", {"discnumber": ["2"], "album": ["Album"]}),
        ])
        self.assertIn("album_number_mismatch", [f.category for f in check.findings])

    def test_lrc_with_unknown_duration_skips_only_duration_check(self):
        result = audit.inspect_lyric_sidecar("[00:10]one\n[00:09]two", ".lrc", None)
        self.assertIn("LRC timestamps go backwards", result)
        self.assertNotIn("LRC timestamp exceeds audio duration", result)


if __name__ == "__main__":
    unittest.main()
