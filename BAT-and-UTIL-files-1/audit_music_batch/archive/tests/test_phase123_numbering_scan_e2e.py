"""Full scans of temporary, silent synthetic albums; no music library is touched."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import wave

spec = importlib.util.spec_from_file_location(
    "audit_numbering_scan_e2e", r"C:\BAT\audit_music_batch\audit_music_batch.py")
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class NumberingScanEndToEnd(unittest.TestCase):
    def test_padding_and_mixed_numbering_survive_real_repeat_scans(self):
        root = Path(tempfile.mkdtemp(prefix="audit_numbering_e2e_synthetic_"))
        source = root / "silent.wav"
        with wave.open(str(source), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(8000)
            wav.writeframes(b"\0\0" * 8000)
        padded = root / "Synthetic Artist" / "2020 - Padded"
        mixed = root / "Synthetic Artist" / "2021 - Mixed"
        padded.mkdir(parents=True)
        mixed.mkdir(parents=True)
        for folder, names in ((padded, ("01_First.flac", "2_Second.flac", "03_Third.flac")),
                              (mixed, ("01_First.flac", "Unnumbered.flac"))):
            for number, name in enumerate(names, 1):
                subprocess.run(["flac", "--silent", "-T", "TITLE=Synthetic",
                                "-T", "ARTIST=Synthetic Artist", "-T", f"ALBUM={folder.name}",
                                "-T", f"TRACKNUMBER={number}", "-o", str(folder / name), str(source)],
                               check=True, capture_output=True)
        before = {p: p.read_bytes() for folder in (padded, mixed) for p in folder.iterdir()}

        def relevant_findings():
            report = audit.BatchAudit(root).audit(embed_lyrics_first=False)
            return sorted((f["category"], str(f.get("path", ""))) for f in report["findings"]
                          if f["category"] in {"inconsistent_track_number_padding",
                                               "album_numbering_unrecognized"})

        first = relevant_findings()
        self.assertIn("inconsistent_track_number_padding", [category for category, _ in first])
        self.assertIn("album_numbering_unrecognized", [category for category, _ in first])
        self.assertEqual(first, relevant_findings())
        self.assertEqual(before, {p: p.read_bytes() for folder in (padded, mixed) for p in folder.iterdir()})
        print(f"Synthetic fixtures retained: {root}")


if __name__ == "__main__":
    unittest.main()
