"""Convergence identities normalize nested path-valued evidence."""
import importlib.util
from pathlib import Path
import sys
import unittest

spec = importlib.util.spec_from_file_location(
    "audit_path_identity", r"C:\BAT\audit_music_batch\audit_music_batch.py")
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class PathEvidenceTests(unittest.TestCase):
    def test_nested_path_and_equivalent_string_identify_same_finding(self):
        base = {"category": "example", "path": "synthetic", "message": "Review"}
        with_path = dict(base, details={"items": [Path("album") / "track.flac"]})
        with_text = dict(base, details={"items": [str(Path("album") / "track.flac")]})
        self.assertEqual(audit.convergence_finding_key(with_path),
                         audit.convergence_finding_key(with_text))


if __name__ == "__main__":
    unittest.main()
