"""Generated playlists, cue sheets and checksums remain untouched."""
import importlib.util
from pathlib import Path
import sys
import tempfile
import unittest

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_disposable_outputs", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class DisposableOutputTests(unittest.TestCase):
    def test_grouped_audio_rename_does_not_rewrite_generated_outputs(self):
        root = Path(tempfile.mkdtemp(prefix="audit_outputs_synthetic_"))
        folder = root / "album"
        folder.mkdir()
        audio = folder / "old.flac"
        audio.write_bytes(b"synthetic audio")
        outputs = [folder / ("index" + ext) for ext in (".m3u", ".m3u8", ".cue", ".sfv")]
        for item in outputs:
            item.write_bytes(b"old.flac\n")
        before = {item: item.read_bytes() for item in outputs}
        finding = {"path": "album", "details": {"renames": [
            {"before": "album/old.flac", "after": "album/new.flac"}]}}
        audit.apply_redundant_album_artist_filename_group(root, finding)
        self.assertTrue((folder / "new.flac").exists())
        self.assertEqual(before, {item: item.read_bytes() for item in outputs})
        print(f"Synthetic fixtures retained: {root}")


if __name__ == "__main__":
    unittest.main()
