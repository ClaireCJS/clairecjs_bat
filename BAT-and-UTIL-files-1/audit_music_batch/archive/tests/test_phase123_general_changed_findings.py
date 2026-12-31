"""Convergence identity covers changed proposals without retrying unchanged ones."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_general_changed", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class GeneralChangedFindingsTests(unittest.TestCase):
    def decide(self, old, new):
        calls = []
        with patch("builtins.print"):
            audit.fresh_convergence_passes(
                {"findings": [old]}, {"decisions": []},
                lambda: {"findings": [new]},
                lambda r: calls.extend(r["findings"]) or {"decisions": [], "applied_codes": ""})
        return calls

    def test_changed_rename_plan_is_reviewed(self):
        old = {"category": "filename_title_capitalization_group", "path": "album", "code": "A",
               "details": {"renames": [{"before": "x.flac", "after": "X.flac"}]}}
        new = {"category": old["category"], "path": "album", "code": "B",
               "details": {"renames": [{"before": "y.flac", "after": "Y.flac"}]}}
        self.assertEqual([new], self.decide(old, new))

    def test_changed_url_proposal_is_reviewed(self):
        old = {"category": "url_comment", "path": "track.flac", "code": "A",
               "details": {"url": "https://example.com/one"}}
        new = {"category": old["category"], "path": old["path"], "code": "B",
               "details": {"url": "https://example.com/two"}}
        self.assertEqual([new], self.decide(old, new))

    def test_unchanged_list_order_and_private_ui_state_do_not_reprompt(self):
        old = {"category": "missing_replaygain", "path": "album", "code": "A",
               "details": {"affected_files": ["a.flac", "b.flac"], "_edited_inline": True}}
        new = {"category": old["category"], "path": "album", "code": "B",
               "details": {"affected_files": ["b.flac", "a.flac"]}}
        self.assertEqual([], self.decide(old, new))

    def test_changed_message_without_details_is_reviewed(self):
        old = {"category": "missing_album_discs", "path": "album", "code": "A",
               "message": "Disc numbers have gaps: 2."}
        new = {"category": old["category"], "path": "album", "code": "B",
               "message": "Disc numbers have gaps: 3."}
        self.assertEqual([new], self.decide(old, new))


if __name__ == "__main__":
    unittest.main()
