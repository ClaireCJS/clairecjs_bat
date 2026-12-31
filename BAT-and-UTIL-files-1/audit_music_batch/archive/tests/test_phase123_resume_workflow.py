"""Remembered-session setup in the shared interactive workflow."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import MagicMock, patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_phase_resume", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class SessionResumeTests(unittest.TestCase):
    def test_remembered_folder_choices_load_without_mutation(self):
        session = MagicMock()
        session.folder_choices.return_value = {
            ("generic", "folder_a"): "folder",
            ("generic", "folder_b"): "stop_folder",
            ("missing_album", "folder_c"): "skip_album",
            ("simplify_punk_genre", "folder_d"): "Punk",
        }
        with patch.object(audit, "_BATCH_SESSION", session), \
             patch.object(audit, "RememberedNoStore"), \
             patch.object(audit, "tracked_rename") as rename:
            result = audit.interactive_apply(
                {"resolved_root": str(Path.cwd()), "findings": []},
                False, key_reader=lambda: self.fail("unexpected input"))
        self.assertEqual([], result["decisions"])
        session.folder_choices.assert_called_once()
        rename.assert_not_called()


if __name__ == "__main__":
    unittest.main()
