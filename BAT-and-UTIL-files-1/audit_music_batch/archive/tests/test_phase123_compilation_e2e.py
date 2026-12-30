"""Exercise a synthetic compilation, timed subtitles and remembered exceptions."""
import importlib.util
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
from unittest import mock
import wave

PROGRAM = Path(r"C:\BAT\audit_music_batch\audit_music_batch.py")
spec = importlib.util.spec_from_file_location("installed_audit_compilation", PROGRAM)
audit = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = audit
spec.loader.exec_module(audit)


class CompilationAuditTests(unittest.TestCase):
    def test_compilation_exception_survives_rescan_and_srt_is_reviewed(self):
        root = Path(tempfile.mkdtemp(prefix="audit_compilation_synthetic_"))
        folder = root / "COMPILATIONS" / "2020 - Synthetic [compilation]"
        folder.mkdir(parents=True)
        wav = root / "source.wav"
        with wave.open(str(wav), "wb") as stream:
            stream.setnchannels(1)
            stream.setsampwidth(2)
            stream.setframerate(8000)
            stream.writeframes(b"\x00\x00" * 8000)
        for number, artist in ((1, "Synthetic A"), (2, "Synthetic B")):
            target = folder / f"{number:02d}_Song.flac"
            subprocess.run(["flac", "--silent", "-o", str(target), str(wav)],
                           check=True, capture_output=True)
            audio = audit.FLAC(target)
            audio["title"] = "Synthetic song"
            audio["artist"] = artist
            audio["album"] = "Synthetic Collection"
            audio["albumartist"] = "Various Artists"
            audio["tracknumber"] = str(number)
            audio["genre"] = "Test"
            audio.save()
        (folder / "01_Song.srt").write_text(
            "1\n00:00:00,000 --> 00:00:00,700\nsynthetic one\n\n"
            "2\n00:00:00,300 --> 00:00:03,000\nsynthetic two\n", encoding="utf-8"
        )
        store = audit.RememberedNoStore(root / "test_decisions.sqlite3")
        with mock.patch.object(audit, "RememberedNoStore", return_value=store):
            report = audit.BatchAudit(root).audit(embed_lyrics_first=False)
            warning = next(f for f in report["findings"]
                           if f["category"] == "album_metadata_inconsistent"
                           and f["details"]["field"] == "artist")
            self.assertEqual("ask_first", warning["severity"])
            lyric = next(f for f in report["findings"]
                         if f["category"] == "lyric_sidecar_review")
            self.assertIn("SRT cues substantially overlap", lyric["message"])
            report["findings"] = [warning]
            audit.interactive_apply(report, use_color=False, key_reader=lambda: "a")
            audit._ALBUM_METADATA_ACCEPTED_THIS_RUN.clear()
            fresh = audit.BatchAudit(root).audit(embed_lyrics_first=False)
            self.assertFalse(any(f["category"] == "album_metadata_inconsistent"
                                 and f.get("details", {}).get("field") == "artist"
                                 for f in fresh["findings"]))
            self.assertTrue(any(f["category"] == "lyric_sidecar_review"
                                for f in fresh["findings"]))
        print(f"Synthetic fixtures retained: {root}")


if __name__ == "__main__":
    unittest.main()
