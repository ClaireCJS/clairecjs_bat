"""A changed human-facing finding with otherwise unchanged details is new."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_changed_message", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class ChangedMessageTests(unittest.TestCase):
    def test_new_message_is_not_hidden_by_unchanged_details(self):
        old = {"category": "album_metadata_inconsistent", "path": "album",
               "code": "A", "message": "artist differs: A, B",
               "details": {"field": "artist", "compilation": True}}
        new = {"category": old["category"], "path": "album", "code": "B",
               "message": "artist differs: A, C", "details": dict(old["details"])}
        calls = []
        with patch("builtins.print"):
            audit.fresh_convergence_passes(
                {"findings": [old]}, {"decisions": []},
                lambda: {"findings": [new]},
                lambda report: calls.extend(report["findings"]) or
                {"applied_codes": "", "decisions": []})
        self.assertEqual([new], calls)


if __name__ == "__main__":
    unittest.main()
