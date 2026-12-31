"""The phase-2 review prompt must respect Ctrl-C without mutation."""
import importlib.util
from pathlib import Path
import sys
import unittest
from unittest.mock import patch

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_interrupt_phase123", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class InterruptTests(unittest.TestCase):
    def test_interrupt_aborts_gap_prompt_without_rename(self):
        root = Path.cwd()
        finding = {"category": "missing_album_tracks", "path": "test_album",
                   "message": "Disc 1 has gaps: 2.", "severity": "ask_first",
                   "code": "A", "details": {"missing": [2]}}
        with patch.object(audit, "RememberedNoStore"), \
             patch.object(audit, "tracked_rename") as rename:
            with self.assertRaises(KeyboardInterrupt):
                audit.interactive_apply({"resolved_root": str(root), "findings": [finding]},
                                        use_color=False, key_reader=lambda: "\x03")
        rename.assert_not_called()
        self.assertIsNone(audit._ACTIVE_CHANGE_GUARD)


if __name__ == "__main__":
    unittest.main()
