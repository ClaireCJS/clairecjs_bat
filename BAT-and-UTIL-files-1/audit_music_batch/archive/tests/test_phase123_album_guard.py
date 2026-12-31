"""Tests of the stale album-audio check using synthetic files only."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_album_guard", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class AlbumGuardTests(unittest.TestCase):
    def setUp(self):
        self.folder = Path(tempfile.mkdtemp(prefix="audit_album_guard_synthetic_"))
        self.audio = self.folder / "01_Synthetic.flac"
        self.audio.write_bytes(b"synthetic audio")
        self.observed = audit.folder_file_states(self.folder)

    def tearDown(self):
        print(f"Synthetic fixtures retained: {self.folder}")

    def test_unchanged_audio_passes_even_with_new_unrelated_note(self):
        (self.folder / "note.txt").write_text("synthetic note", encoding="utf-8")
        audit.ensure_album_audio_unchanged_since_scan(self.folder, self.observed)
        self.assertEqual(b"synthetic audio", self.audio.read_bytes())

    def test_replaced_audio_state_is_rejected(self):
        real = audit.action_file_state
        def changed(path):
            state = real(path)
            return [state[0] + 1, *state[1:]] if Path(path) == self.audio else state
        with patch.object(audit, "action_file_state", side_effect=changed):
            with self.assertRaisesRegex(audit.ExternalFileChange, "no folder was renamed"):
                audit.ensure_album_audio_unchanged_since_scan(self.folder, self.observed)

    def test_added_audio_is_rejected(self):
        (self.folder / "02_Synthetic.flac").write_bytes(b"synthetic extra")
        with self.assertRaises(audit.ExternalFileChange):
            audit.ensure_album_audio_unchanged_since_scan(self.folder, self.observed)

    def test_missing_audio_is_rejected_without_deleting_it(self):
        self.audio.rename(self.folder / "01_Synthetic.backup")
        with self.assertRaises(audit.ExternalFileChange):
            audit.ensure_album_audio_unchanged_since_scan(self.folder, self.observed)
        self.assertEqual(b"synthetic audio", (self.folder / "01_Synthetic.backup").read_bytes())


if __name__ == "__main__":
    unittest.main()
