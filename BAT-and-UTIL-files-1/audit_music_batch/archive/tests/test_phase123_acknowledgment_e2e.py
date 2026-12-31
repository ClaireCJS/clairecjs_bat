"""Actual synthetic compilation acceptance and verification-pass integration."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest.mock import patch
import wave

p = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("audit_ack_e2e", p)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class AcknowledgmentEndToEndTests(unittest.TestCase):
    def test_new_compilation_acknowledgment_is_verified(self):
        root = Path(tempfile.mkdtemp(prefix="audit_ack_e2e_synthetic_"))
        folder = root / "COMPILATIONS" / "2020 - Synthetic [compilation]"
        folder.mkdir(parents=True)
        source = root / "source.wav"
        with wave.open(str(source), "wb") as wav:
            wav.setnchannels(1)
            wav.setsampwidth(2)
            wav.setframerate(8000)
            wav.writeframes(b"\x00\x00" * 8000)
        for number, artist in ((1, "Synthetic A"), (2, "Synthetic B")):
            track = folder / f"{number:02d}_Song.flac"
            subprocess.run(["flac", "--silent", "-o", str(track), str(source)],
                           check=True, capture_output=True)
            tags = audit.FLAC(track)
            tags["title"] = "Synthetic"
            tags["artist"] = artist
            tags["album"] = "Synthetic Collection"
            tags["albumartist"] = "Various Artists"
            tags["tracknumber"] = str(number)
            tags["genre"] = "Test"
            tags.save()
        store = audit.RememberedNoStore(root / "test_decisions.sqlite3")
        before = {p: p.read_bytes() for p in folder.iterdir()}
        def scan():
            report = audit.BatchAudit(root).audit(embed_lyrics_first=False)
            report["findings"] = [
                f for f in report["findings"]
                if f["category"] == "album_metadata_inconsistent"
                and f.get("details", {}).get("field") == "artist"]
            return report
        with patch.object(audit, "RememberedNoStore", return_value=store):
            final, _, state = audit.fresh_convergence_passes(
                {"findings": []}, {"decisions": []}, scan,
                lambda report: audit.interactive_apply(report, False, key_reader=lambda: "a"))
        self.assertEqual("settled", state)
        self.assertEqual([], final["findings"])
        self.assertEqual("accept", store.folder_choice("album_metadata_inconsistent:artist", folder))
        self.assertEqual(before, {p: p.read_bytes() for p in folder.iterdir()})
        print(f"Synthetic fixtures retained: {root}")


if __name__ == "__main__":
    unittest.main()
