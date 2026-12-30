"""Phase 2 review prompt branches; no real album or root-folder renames."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_interactive_phase123", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class InteractiveBranches(unittest.TestCase):
    def setUp(self):
        self.root = Path.cwd()
        self.finding = {"category": "missing_album_tracks", "path": "test_album",
                        "message": "Disc 1 has gaps: 2.", "severity": "ask_first",
                        "code": "A", "details": {"missing": [2]}}
        self.data = {"resolved_root": str(self.root), "findings": [self.finding]}
        audit._ALBUM_METADATA_ACCEPTED_THIS_RUN.clear()

    def test_decline_and_invalid_key_do_not_rename(self):
        keys = iter(["?", "n"])
        with patch.object(audit, "RememberedNoStore"), \
             patch.object(audit, "tracked_rename") as rename, \
             patch.object(audit, "invalid_key_beep") as beep:
            result = audit.interactive_apply(self.data, False, key_reader=lambda: next(keys))
        rename.assert_not_called()
        beep.assert_called_once()
        self.assertEqual("A", result["skipped_codes"])

    def test_search_opens_musicbrainz_without_rename(self):
        with patch.object(audit, "RememberedNoStore"), \
             patch.object(audit, "tracked_rename") as rename, \
             patch("webbrowser.open", return_value=True) as browser:
            result = audit.interactive_apply(self.data, False, key_reader=lambda: "s")
        rename.assert_not_called()
        self.assertIn("musicbrainz.org/search?", browser.call_args.args[0])
        self.assertEqual("A", result["skipped_codes"])

    def test_collision_does_not_rename(self):
        with patch.object(audit, "RememberedNoStore"), \
             patch.object(audit, "tracked_rename") as rename, \
             patch.object(Path, "exists", return_value=True):
            result = audit.interactive_apply(self.data, False, key_reader=lambda: "i")
        rename.assert_not_called()
        self.assertEqual("A", result["failed_codes"])

    def test_search_exception_is_recorded_as_failure(self):
        with patch.object(audit, "RememberedNoStore"), \
             patch("webbrowser.open", side_effect=OSError("unavailable")):
            result = audit.interactive_apply(self.data, False, key_reader=lambda: "s")
        self.assertEqual("A", result["failed_codes"])

    def test_compilation_once_and_permanent_acknowledgment(self):
        self.finding.update(category="album_metadata_inconsistent",
                            details={"field": "artist", "compilation": True})
        with patch.object(audit, "RememberedNoStore") as store:
            store.return_value.folder_choice.return_value = None
            result = audit.interactive_apply(self.data, False, key_reader=lambda: "y")
            store.return_value.remember_folder_choice.assert_not_called()
            self.assertEqual("A", result["skipped_codes"])
            audit._ALBUM_METADATA_ACCEPTED_THIS_RUN.clear()
            audit.interactive_apply(self.data, False, key_reader=lambda: "a")
            store.return_value.remember_folder_choice.assert_called_once()

    def test_previously_remembered_compilation_does_not_prompt(self):
        self.finding.update(category="album_metadata_inconsistent",
                            details={"field": "artist", "compilation": True})
        with patch.object(audit, "RememberedNoStore") as store:
            store.return_value.folder_choice.return_value = "accept"
            result = audit.interactive_apply(
                self.data, False, key_reader=lambda: self.fail("unexpected prompt"))
        self.assertEqual("A", result["skipped_codes"])


if __name__ == "__main__":
    unittest.main()
