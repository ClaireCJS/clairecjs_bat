"""A failed MusicBrainz browser launch must be reported to the user."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_browser_failure", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class BrowserFailureTests(unittest.TestCase):
    def test_browser_refusal_is_failure_not_claimed_search(self):
        finding = {"category": "missing_album_tracks", "path": "synthetic_album",
                   "message": "A track is missing.", "severity": "ask_first",
                   "code": "A", "details": {"missing": [2]}}
        with patch.object(audit, "RememberedNoStore"), \
             patch("webbrowser.open", return_value=False):
            result = audit.interactive_apply(
                {"resolved_root": str(Path.cwd()), "findings": [finding]},
                False, key_reader=lambda: "s")
        self.assertEqual("A", result["failed_codes"])
        self.assertNotIn("opened_musicbrainz_search", result["decisions"][0]["actions"])


if __name__ == "__main__":
    unittest.main()
